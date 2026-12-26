"""Interview guides: the same questions for everyone who applies for a job.

A model may draft them from the job's criteria. It never sees an applicant, and
nothing it writes is used until a named person approves it.
"""
from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.brain_service.main import optional_brain_client
from shared.audit import audit
from shared.auth.dependencies import require_member, require_tenant_id
from shared.brain import BrainClient, BrainConfig, BrainError
from shared.brain import tasks
from shared.brain.config import get_brain_config
from shared.brain.tasks import ACTIVE, TaskStatus
from shared.core.database import get_db_dependency
from shared.core.models.identity import User
from shared.core.models.interview_guide import InterviewGuide
from shared.core.models.recruitment import Job
from shared.interview_guides.checks import Warning, check_guide
from shared.interview_guides.service import KIND, job_criteria
from shared.interview_guides.workflow import GUIDE_WORKFLOW, MAX_CRITERIA, MAX_QUESTIONS
from shared.middleware.rate_limit import rate_limit_ai

router = APIRouter()

Db = Annotated[AsyncSession, Depends(get_db_dependency)]
Tenant = Annotated[str, Depends(require_tenant_id)]
Member = Annotated[dict, Depends(require_member)]
Brain = Annotated[BrainClient | None, Depends(optional_brain_client)]


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    criterion: str = Field(min_length=1, max_length=200)
    question: str = Field(min_length=10, max_length=500)
    look_for: str = Field(min_length=5, max_length=800)
    follow_up: str | None = Field(default=None, max_length=500)


class GuideCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: str
    origin: Literal["ai", "person"]
    language: Literal["en", "fr"] = "en"


class GuideEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    questions: list[Question] = Field(max_length=MAX_QUESTIONS)


class GuideApproval(BaseModel):
    """Carries the questions, so a person approves what is on their screen and nothing else."""

    model_config = ConfigDict(extra="forbid")

    questions: list[Question] = Field(min_length=1, max_length=MAX_QUESTIONS)
    accept_warnings: bool = False


class GuideRead(BaseModel):
    id: str
    job_id: str
    origin: str
    status: str
    error: str | None
    waiting_until: datetime | None
    questions: list[Question]
    warnings: list[Warning]
    requested_by_name: str
    edited_by_name: str | None
    created_at: datetime
    version: int | None
    approved_by_name: str | None
    approved_at: datetime | None


class JobGuides(BaseModel):
    criteria: list[str]
    can_edit: bool
    approved: GuideRead | None
    draft: GuideRead | None


def _may_edit(user: dict) -> bool:
    return str(user.get("role", "")).lower() != "interviewer"


def require_editor(user: Member) -> dict:
    if not _may_edit(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Interviewers use the guide but do not change it")
    return user


Editor = Annotated[dict, Depends(require_editor)]


def _read(guide: InterviewGuide, criteria: list[str]) -> GuideRead:
    questions = [Question.model_construct(**q) for q in guide.questions]
    ready = guide.status == TaskStatus.SUCCEEDED.value
    return GuideRead(
        **{name: getattr(guide, name) for name in GuideRead.model_fields if name not in {"questions", "warnings"}},
        questions=questions,
        warnings=check_guide(questions, criteria) if ready else [],
    )


async def _job(db: AsyncSession, tenant_id: str, job_id: str, *, lock: bool = False) -> Job:
    stmt = select(Job).where(Job.id == job_id, Job.tenant_id == tenant_id)
    job = (await db.execute(stmt.with_for_update() if lock else stmt)).scalar_one_or_none()
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    return job


async def _draft(db: AsyncSession, tenant_id: str, guide_id: str) -> tuple[InterviewGuide, Job]:
    """The guide with its job locked, so an edit and an approval take turns."""
    found = select(InterviewGuide.job_id).where(InterviewGuide.id == guide_id, InterviewGuide.tenant_id == tenant_id)
    job_id = (await db.execute(found)).scalar_one_or_none()
    if job_id is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Interview guide not found")
    job = await _job(db, tenant_id, job_id, lock=True)
    guide = await db.get(InterviewGuide, guide_id, populate_existing=True)
    if guide is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Interview guide not found")
    if guide.approved_at:
        raise HTTPException(status.HTTP_409_CONFLICT, "This guide is approved and cannot change. Start a new draft.")
    return guide, job


def _require_ready(guide: InterviewGuide) -> None:
    if guide.status != TaskStatus.SUCCEEDED.value:
        raise HTTPException(status.HTTP_409_CONFLICT, "There is no finished draft to change")


async def _name(db: AsyncSession, user: dict) -> str:
    name = (await db.execute(select(User.full_name).where(User.id == user["id"]))).scalar_one_or_none()
    return name or user.get("email") or user["id"]


async def _latest(db: AsyncSession, tenant_id: str, job_id: str, *conditions: Any) -> InterviewGuide | None:
    stmt = select(InterviewGuide).where(InterviewGuide.tenant_id == tenant_id, InterviewGuide.job_id == job_id, *conditions)
    return (await db.execute(stmt.order_by(InterviewGuide.created_at.desc()).limit(1))).scalar_one_or_none()


@router.get("", response_model=JobGuides, summary="The approved guide of a job, and the draft")
async def guides_of_job(job_id: str, db: Db, tenant_id: Tenant, user: Member, client: Brain) -> JobGuides:
    criteria = job_criteria(await _job(db, tenant_id, job_id))
    draft = await _latest(db, tenant_id, job_id, InterviewGuide.approved_at.is_(None)) if _may_edit(user) else None
    if draft and client is not None and tasks.due_for_check(draft):
        draft = await tasks.advance(db, client, KIND, draft.id)
    approved = await _latest(db, tenant_id, job_id, InterviewGuide.approved_at.is_not(None), InterviewGuide.retired_at.is_(None))
    return JobGuides(
        criteria=criteria,
        can_edit=_may_edit(user),
        approved=_read(approved, criteria) if approved else None,
        draft=_read(draft, criteria) if draft else None,
    )


@router.post(
    "",
    response_model=GuideRead,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start a draft, written by AI or by hand",
    dependencies=[Depends(rate_limit_ai())],
)
async def start_draft(
    data: GuideCreate, db: Db, tenant_id: Tenant, user: Editor, client: Brain, config: BrainConfig = Depends(get_brain_config)
) -> GuideRead:
    ai = data.origin == "ai"
    if ai and client is None:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, {"code": "ai_unavailable", "message": config.unavailable_reason()}
        )
    # The job row is the mutex: two clicks cannot start two runs.
    job = await _job(db, tenant_id, data.job_id, lock=True)
    criteria = job_criteria(job)
    if not criteria:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Add criteria to the job first. The questions come from them.")
    if ai and len(criteria) > MAX_CRITERIA:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"An AI draft covers up to {MAX_CRITERIA} criteria.")
    open_draft = await _latest(db, tenant_id, job.id, InterviewGuide.approved_at.is_(None))
    if open_draft:
        if open_draft.status in (*ACTIVE, TaskStatus.SUCCEEDED.value):
            raise HTTPException(status.HTTP_409_CONFLICT, "This job already has a draft. Approve it or discard it first.")
        await db.delete(open_draft)  # failed or cancelled, and it holds no questions
    guide = InterviewGuide(
        tenant_id=tenant_id,
        job_id=job.id,
        origin=data.origin,
        language=data.language,
        criteria=criteria,
        requested_by=user["id"],
        requested_by_name=await _name(db, user),
        status=(TaskStatus.QUEUED if ai else TaskStatus.SUCCEEDED).value,
        workflow_id=GUIDE_WORKFLOW.id if ai else None,
        workflow_version=GUIDE_WORKFLOW.version if ai else None,
    )
    db.add(guide)
    await db.commit()
    if ai and client is not None:
        guide = await tasks.advance(db, client, KIND, guide.id) or guide
    return _read(guide, criteria)


@router.put("/{guide_id}/questions", response_model=GuideRead, summary="Change a draft")
async def edit_draft(guide_id: str, data: GuideEdit, db: Db, tenant_id: Tenant, user: Editor) -> GuideRead:
    guide, job = await _draft(db, tenant_id, guide_id)
    _require_ready(guide)
    guide.questions = [q.model_dump() for q in data.questions]
    guide.edited_by_name = await _name(db, user)
    await db.commit()
    return _read(guide, job_criteria(job))


@router.post("/{guide_id}/approve", response_model=GuideRead, summary="Approve the questions on the screen")
async def approve(guide_id: str, data: GuideApproval, db: Db, tenant_id: Tenant, user: Editor) -> GuideRead:
    guide, job = await _draft(db, tenant_id, guide_id)
    _require_ready(guide)
    criteria = job_criteria(job)
    warnings = check_guide(data.questions, criteria)
    if warnings and not data.accept_warnings:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            {
                "code": "guide_warnings",
                "message": "Read the warnings and accept them, or change the questions.",
                "warnings": [w.model_dump() for w in warnings],
            },
        )
    name, questions, now = await _name(db, user), [q.model_dump() for q in data.questions], tasks.now()
    if questions != guide.questions:
        guide.edited_by_name = name
    last = await db.execute(select(func.max(InterviewGuide.version)).where(InterviewGuide.job_id == job.id))
    current = await db.execute(
        select(InterviewGuide).where(
            InterviewGuide.job_id == job.id, InterviewGuide.approved_at.is_not(None), InterviewGuide.retired_at.is_(None)
        )
    )
    for old in current.scalars():
        old.retired_at = now
    guide.questions = questions
    guide.version = (last.scalar_one() or 0) + 1
    guide.approved_by, guide.approved_by_name, guide.approved_at = user["id"], name, now
    await audit(
        db,
        tenant_id=tenant_id,
        action="interview_guide.approved",
        resource_type="interview_guide",
        resource_id=guide.id,
        actor_id=user["id"],
        actor_email=user.get("email"),
        details={"job_id": job.id, "version": guide.version, "origin": guide.origin, "warnings_accepted": len(warnings)},
    )
    await db.commit()
    return _read(guide, criteria)


@router.delete("/{guide_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Discard a draft")
async def discard(guide_id: str, db: Db, tenant_id: Tenant, _user: Editor, client: Brain) -> Response:
    guide, _ = await _draft(db, tenant_id, guide_id)
    if guide.status in ACTIVE and guide.brain_run_id and client is not None:
        try:
            await client.cancel_run(guide.brain_run_id, actor=tasks.ACTOR, reason="The draft was discarded")
        except BrainError:
            pass  # the run ends by itself, and its result has nowhere to go
    await db.delete(guide)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
