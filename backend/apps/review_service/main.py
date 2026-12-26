"""Application review: evidence per criterion, and the decision a person signs.

No endpoint here calls a model or computes a score.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.decision_letter_service.main import LetterRead
from shared.audit import audit
from shared.auth.dependencies import require_member, require_tenant_id
from shared.core.database import get_db_dependency
from shared.core.models.application import PIPELINE_STAGES, Application, ApplicationStage
from shared.core.models.candidate import Candidate
from shared.core.models.identity import User
from shared.core.models.recruitment import Job
from shared.core.models.review import ApplicationEvidence, DecisionLetter, HiringDecision, needs_decision, sync_candidate_status

router = APIRouter()

Source = Literal["resume", "work_sample", "interview", "reference", "other"]


class EvidenceCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    criterion: str = Field(min_length=1, max_length=200)
    source: Source
    supports: bool = True
    excerpt: str = Field(min_length=10, max_length=2000)


class EvidenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    criterion: str
    source: str
    supports: bool
    excerpt: str
    quote: str | None = Field(description="Words from a transcript that the candidate agreed to")
    author_id: str
    author_name: str
    created_at: datetime


class DecisionCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    from_stage: ApplicationStage = Field(description="The stage the person was looking at")
    to_stage: ApplicationStage
    reason: str = Field(min_length=20, max_length=4000)


class DecisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    from_stage: str
    to_stage: str
    reason: str
    decided_by_name: str
    evidence_snapshot: list[dict[str, Any]]
    created_at: datetime
    letter: LetterRead | None = Field(default=None, description="What the candidate was shown, and their answer")


class ReviewSummary(BaseModel):
    id: str
    candidate_id: str
    candidate_name: str
    job_id: str
    job_title: str
    stage: str
    applied_at: datetime
    last_stage_change: datetime
    criteria_total: int
    criteria_with_evidence: int


class ReviewList(BaseModel):
    data: list[ReviewSummary]
    total: int
    by_stage: dict[str, int]


class ReviewDetail(ReviewSummary):
    candidate_email: str
    candidate_location: str | None
    can_decide: bool
    criteria: list[str]
    evidence: list[EvidenceRead]
    decisions: list[DecisionRead]


def criteria_of(job: Job) -> list[str]:
    try:
        raw = json.loads(job.required_skills or "[]")
    except ValueError:
        raw = []
    return list(dict.fromkeys(str(item).strip() for item in raw if str(item).strip()))


def _reviewed(job: Job, evidence: list[ApplicationEvidence]) -> list[str]:
    """The job's criteria, then any that were removed after evidence was written."""
    return list(dict.fromkeys([*criteria_of(job), *(e.criterion for e in evidence)]))


def _may_decide(user: dict) -> bool:
    """Interviewers add evidence. They do not decide alone."""
    return str(user.get("role", "")).lower() != "interviewer"


def _summary(application: Application, candidate: Candidate, job: Job, covered: set[str]) -> dict[str, Any]:
    criteria = criteria_of(job)
    return {
        "id": application.id,
        "candidate_id": candidate.id,
        "candidate_name": candidate.full_name,
        "job_id": job.id,
        "job_title": job.title,
        "stage": ApplicationStage(application.stage).value,
        "applied_at": application.applied_at,
        "last_stage_change": application.last_stage_change,
        "criteria_total": len(criteria),
        "criteria_with_evidence": len(covered.intersection(criteria)),
    }


def _joined(tenant_id: str):
    return (
        select(Application, Candidate, Job)
        .join(Candidate, (Candidate.id == Application.candidate_id) & (Candidate.tenant_id == tenant_id))
        .join(Job, (Job.id == Application.job_id) & (Job.tenant_id == tenant_id))
        .where(Application.tenant_id == tenant_id)
    )


async def _load(db: AsyncSession, tenant_id: str, application_id: str, *, lock: bool = False):
    query = _joined(tenant_id).where(Application.id == application_id)
    if lock:
        query = query.with_for_update(of=Application)
    row = (await db.execute(query)).first()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")
    return row


async def _evidence(db: AsyncSession, application_id: str) -> list[ApplicationEvidence]:
    rows = await db.execute(
        select(ApplicationEvidence)
        .where(ApplicationEvidence.application_id == application_id)
        .order_by(ApplicationEvidence.created_at)
    )
    return list(rows.scalars())


async def _name(db: AsyncSession, user: dict) -> str:
    name = (await db.execute(select(User.full_name).where(User.id == user["id"]))).scalar_one_or_none()
    return name or user.get("email") or user["id"]


@router.get("", response_model=ReviewList, summary="Applications in this workspace")
async def list_reviews(
    job_id: str | None = None,
    stage: ApplicationStage | None = None,
    limit: int = Query(200, ge=1, le=500),
    tenant_id: str = Depends(require_tenant_id),
    _user: dict = Depends(require_member),
    db: AsyncSession = Depends(get_db_dependency),
) -> ReviewList:
    joined = _joined(tenant_id)
    if job_id:
        joined = joined.where(Application.job_id == job_id)

    counted = joined.with_only_columns(Application.stage, func.count()).group_by(Application.stage)
    counts = {ApplicationStage(s).value: n for s, n in (await db.execute(counted)).all()}
    by_stage = {name: counts.get(name, 0) for name in PIPELINE_STAGES}

    if stage:
        joined = joined.where(Application.stage == stage)
    rows = (await db.execute(joined.order_by(Application.last_stage_change).limit(limit))).all()

    covered: dict[str, set[str]] = {}
    pairs = await db.execute(
        select(ApplicationEvidence.application_id, ApplicationEvidence.criterion)
        .where(ApplicationEvidence.tenant_id == tenant_id, ApplicationEvidence.application_id.in_([r[0].id for r in rows]))
        .distinct()
    )
    for application_id, criterion in pairs.all():
        covered.setdefault(application_id, set()).add(criterion)

    return ReviewList(
        data=[ReviewSummary(**_summary(a, c, j, covered.get(a.id, set()))) for a, c, j in rows],
        total=by_stage[stage.value] if stage else sum(by_stage.values()),
        by_stage=by_stage,
    )


@router.get("/{application_id}", response_model=ReviewDetail, summary="One application with its evidence")
async def get_review(
    application_id: str,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_member),
    db: AsyncSession = Depends(get_db_dependency),
) -> ReviewDetail:
    application, candidate, job = await _load(db, tenant_id, application_id)
    evidence = await _evidence(db, application_id)
    decisions = await db.execute(
        select(HiringDecision, DecisionLetter)
        .outerjoin(DecisionLetter, DecisionLetter.decision_id == HiringDecision.id)
        .where(HiringDecision.application_id == application_id)
        .order_by(HiringDecision.created_at.desc())
    )
    return ReviewDetail(
        **_summary(application, candidate, job, {e.criterion for e in evidence}),
        candidate_email=candidate.email,
        candidate_location=candidate.location,
        can_decide=_may_decide(user),
        criteria=_reviewed(job, evidence),
        evidence=[EvidenceRead.model_validate(e) for e in evidence],
        decisions=[
            DecisionRead.model_validate(d).model_copy(update={"letter": LetterRead.model_validate(letter) if letter else None})
            for d, letter in decisions.tuples()
        ],
    )


@router.post("/{application_id}/evidence", response_model=EvidenceRead, status_code=status.HTTP_201_CREATED, summary="Add evidence")
async def add_evidence(
    application_id: str,
    data: EvidenceCreate,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_member),
    db: AsyncSession = Depends(get_db_dependency),
) -> ApplicationEvidence:
    _, _, job = await _load(db, tenant_id, application_id)
    if data.criterion not in criteria_of(job):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "This is not a criterion of the job")
    row = ApplicationEvidence(
        tenant_id=tenant_id,
        application_id=application_id,
        author_id=user["id"],
        author_name=await _name(db, user),
        **data.model_dump(),
    )
    db.add(row)
    await db.commit()
    return row


@router.delete("/{application_id}/evidence/{evidence_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Remove your own evidence")
async def remove_evidence(
    application_id: str,
    evidence_id: str,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_member),
    db: AsyncSession = Depends(get_db_dependency),
) -> Response:
    row = await db.get(ApplicationEvidence, evidence_id)
    if row is None or row.tenant_id != tenant_id or row.application_id != application_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Evidence not found")
    if row.author_id != user["id"]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the author can remove this evidence")
    await db.delete(row)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{application_id}/decisions", response_model=DecisionRead, status_code=status.HTTP_201_CREATED, summary="Record a decision")
async def record_decision(
    application_id: str,
    data: DecisionCreate,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_member),
    db: AsyncSession = Depends(get_db_dependency),
) -> HiringDecision:
    if not _may_decide(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Interviewers can add evidence but not decide")
    application, candidate, job = await _load(db, tenant_id, application_id, lock=True)
    current = ApplicationStage(application.stage)
    if current != data.from_stage:
        raise HTTPException(status.HTTP_409_CONFLICT, f"This application moved to {current.value}. Reload and review it again.")
    if not needs_decision(current, data.to_stage):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "This move does not need a decision")

    evidence = await _evidence(db, application_id)
    decision = HiringDecision(
        tenant_id=tenant_id,
        application_id=application_id,
        from_stage=current.value,
        to_stage=data.to_stage.value,
        reason=data.reason,
        decided_by=user["id"],
        decided_by_name=await _name(db, user),
        evidence_snapshot=[
            {
                "criterion": criterion,
                "evidence": [
                    {"source": e.source, "supports": e.supports, "excerpt": e.excerpt, "author": e.author_name}
                    for e in evidence
                    if e.criterion == criterion
                ],
            }
            for criterion in _reviewed(job, evidence)
        ],
    )
    application.stage = data.to_stage
    application.last_stage_change = datetime.now(timezone.utc).replace(tzinfo=None)
    db.add_all([decision, application])
    await db.flush()
    await sync_candidate_status(db, candidate)
    await audit(
        db,
        tenant_id=tenant_id,
        action="application.decision",
        resource_type="candidate_application",
        resource_id=application_id,
        actor_id=user["id"],
        actor_email=user.get("email"),
        details={"decision_id": decision.id, "candidate_id": candidate.id, "job_id": job.id, "from": current.value, "to": data.to_stage.value},
    )
    await db.commit()
    return decision
