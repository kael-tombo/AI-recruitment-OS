"""The person a decision is about can read it, with its reason and evidence, and answer.

They need no account: a one-time code opens it. They read the record itself, so
nobody can send a softer reason than the one that was written down. No model is
involved, and an answer changes no stage. Only a new recorded decision does.
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.audit import audit
from shared.auth.dependencies import require_member, require_tenant_id
from shared.brain.tasks import now
from shared.core.database import get_db_dependency
from shared.core.models.application import Application
from shared.core.models.candidate import Candidate
from shared.core.models.identity import User
from shared.core.models.notification import Notification
from shared.core.models.recruitment import Job
from shared.core.models.review import DecisionLetter, HiringDecision
from shared.core.models.tenant import Tenant
from shared.middleware.rate_limit import RateLimiter

router = APIRouter()

Db = Annotated[AsyncSession, Depends(get_db_dependency)]
MyTenant = Annotated[str, Depends(require_tenant_id)]

# Anyone can post a code here, so the limit is per network address.
_limiter = RateLimiter("decision_letter", per_minute=20, per_day=500)


async def limit_by_address(request: Request) -> None:
    address = request.client.host if request.client else "unknown"
    if not (await _limiter.check(address)).allowed:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many tries. Wait a minute and try again.")


def require_decider(user: dict = Depends(require_member)) -> dict:
    if str(user.get("role", "")).lower() == "interviewer":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "A recruiter or hiring manager writes to the candidate")
    return user


Decider = Annotated[dict, Depends(require_decider)]


class LetterCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision_id: str
    days: int = Field(default=60, ge=7, le=180)


class LetterRead(BaseModel):
    """What the workspace sees."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
    first_opened_at: datetime | None
    answer: str | None
    answered_at: datetime | None
    reply: str | None
    replied_by_name: str | None
    replied_at: datetime | None


class LetterCreated(LetterRead):
    code: str = Field(description="Shown once. AIROS keeps only a hash of it.")


class WaitingAnswer(BaseModel):
    application_id: str
    candidate_name: str
    job_title: str
    answered_at: datetime


class Reply(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    reply: str = Field(min_length=20, max_length=4000)


class Code(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # In the body, so the code does not reach access logs.
    code: str = Field(min_length=1, max_length=200)


class Answer(Code):
    answer: str = Field(min_length=20, max_length=4000)


class ShownEvidence(BaseModel):
    source: str
    supports: bool
    excerpt: str | None  # None: a reference, whose author was not asked


class ShownCriterion(BaseModel):
    criterion: str
    evidence: list[ShownEvidence]


class OpenLetter(BaseModel):
    """What the candidate sees."""

    candidate_name: str
    workspace_name: str | None
    job_title: str
    outcome: str
    decided_at: datetime
    decided_by_name: str
    reason: str
    criteria: list[ShownCriterion]
    replaced: bool = Field(description="A newer decision was recorded for this application")
    expires_at: datetime
    answer: str | None
    answered_at: datetime | None
    reply: str | None
    replied_by_name: str | None
    replied_at: datetime | None


def _hash(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


def _with_people(*columns: Any):
    return (
        select(*columns)
        .select_from(DecisionLetter)
        .join(HiringDecision, HiringDecision.id == DecisionLetter.decision_id)
        .join(Application, Application.id == HiringDecision.application_id)
        .join(Candidate, Candidate.id == Application.candidate_id)
        .join(Job, Job.id == Application.job_id)
        .where(DecisionLetter.revoked_at.is_(None), DecisionLetter.expires_at > now())
    )


async def _of_tenant(db: AsyncSession, tenant_id: str, letter_id: str) -> tuple[DecisionLetter, HiringDecision]:
    stmt = (
        select(DecisionLetter, HiringDecision)
        .join(HiringDecision, HiringDecision.id == DecisionLetter.decision_id)
        .where(DecisionLetter.id == letter_id, DecisionLetter.tenant_id == tenant_id)
        .with_for_update(of=DecisionLetter)
    )
    row = (await db.execute(stmt)).first()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Letter not found")
    return row._tuple()


async def _log(db: AsyncSession, user: dict, letter: DecisionLetter, application_id: str, action: str) -> None:
    await audit(
        db, tenant_id=letter.tenant_id, action=f"decision_letter.{action}", resource_type="candidate_application",
        resource_id=application_id, actor_id=user["id"], actor_email=user.get("email"),
        details={"letter_id": letter.id, "decision_id": letter.decision_id},
    )


@router.post("", response_model=LetterCreated, status_code=status.HTTP_201_CREATED, summary="Let the candidate read a decision")
async def create_letter(data: LetterCreate, db: Db, tenant_id: MyTenant, user: Decider) -> LetterCreated:
    """Asked again, it gives a new code and the old one stops working. An answer is kept."""
    # The decision row is the mutex: two clicks cannot make two letters.
    stmt = select(HiringDecision).where(HiringDecision.id == data.decision_id, HiringDecision.tenant_id == tenant_id)
    decision = (await db.execute(stmt.with_for_update())).scalar_one_or_none()
    if decision is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Decision not found")
    found = await db.execute(select(DecisionLetter).where(DecisionLetter.decision_id == decision.id))
    letter = found.scalar_one_or_none()
    code = secrets.token_urlsafe(32)
    expires_at = now() + timedelta(days=data.days)
    if letter is None:
        letter = DecisionLetter(
            tenant_id=tenant_id, decision_id=decision.id, created_by=user["id"], code_hash=_hash(code), expires_at=expires_at
        )
        db.add(letter)
    else:
        letter.code_hash, letter.expires_at, letter.revoked_at, letter.created_by = _hash(code), expires_at, None, user["id"]
    await db.flush()
    await _log(db, user, letter, decision.application_id, "created")
    await db.commit()
    return LetterCreated(**LetterRead.model_validate(letter).model_dump(), code=code)


@router.get("/waiting", response_model=list[WaitingAnswer], summary="Answers nobody replied to, oldest first")
async def waiting_answers(db: Db, tenant_id: MyTenant, _user: dict = Depends(require_member)) -> list[WaitingAnswer]:
    """Only while the link is open: a reply to a closed one would reach nobody."""
    stmt = _with_people(Application.id, Candidate.full_name, Job.title, DecisionLetter.answered_at).where(
        DecisionLetter.tenant_id == tenant_id, DecisionLetter.answer.is_not(None), DecisionLetter.reply.is_(None)
    )
    rows = await db.execute(stmt.order_by(DecisionLetter.answered_at).limit(100))
    return [
        WaitingAnswer(application_id=id_, candidate_name=name, job_title=title, answered_at=at) for id_, name, title, at in rows.tuples()
    ]


@router.post("/{letter_id}/revoke", response_model=LetterRead, summary="Close the candidate's link")
async def revoke(letter_id: str, db: Db, tenant_id: MyTenant, user: Decider) -> DecisionLetter:
    letter, decision = await _of_tenant(db, tenant_id, letter_id)
    if letter.revoked_at is None:
        letter.revoked_at = now()
        await _log(db, user, letter, decision.application_id, "revoked")
        await db.commit()
    return letter


@router.post("/{letter_id}/reply", response_model=LetterRead, summary="Reply to the candidate's answer")
async def reply(letter_id: str, data: Reply, db: Db, tenant_id: MyTenant, user: Decider) -> DecisionLetter:
    letter, decision = await _of_tenant(db, tenant_id, letter_id)
    if letter.answer is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "The candidate has not answered")
    if letter.reply is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Someone already replied. Reload to read it.")
    name = (await db.execute(select(User.full_name).where(User.id == user["id"]))).scalar_one_or_none()
    letter.reply = data.reply
    letter.replied_by_name = name or user.get("email") or user["id"]
    letter.replied_at = now()
    await _log(db, user, letter, decision.application_id, "replied")
    await db.commit()
    return letter


async def _opened(db: AsyncSession, code: str, *, lock: bool = False) -> tuple[Any, ...]:
    stmt = _with_people(DecisionLetter, HiringDecision, Candidate, Job).where(DecisionLetter.code_hash == _hash(code))
    row = (await db.execute(stmt.with_for_update(of=DecisionLetter) if lock else stmt)).first()
    if row is None:  # one answer for wrong, closed and expired
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This link does not open anything. It may have expired. Ask the employer for a new one.")
    return row._tuple()


async def _shown(db: AsyncSession, letter: DecisionLetter, decision: HiringDecision, candidate: Candidate, job: Job) -> OpenLetter:
    workspace = await db.get(Tenant, letter.tenant_id)
    newest = select(HiringDecision.id).where(HiringDecision.application_id == decision.application_id)
    newest = newest.order_by(HiringDecision.created_at.desc()).limit(1)
    return OpenLetter(
        candidate_name=candidate.full_name,
        workspace_name=workspace.name if workspace else None,
        job_title=job.title,
        outcome=decision.to_stage,
        decided_at=decision.created_at,
        decided_by_name=decision.decided_by_name,
        reason=decision.reason,
        criteria=[
            ShownCriterion(
                criterion=row["criterion"],
                evidence=[
                    ShownEvidence(source=e["source"], supports=e["supports"], excerpt=None if e["source"] == "reference" else e["excerpt"])
                    for e in row["evidence"]
                ],
            )
            for row in decision.evidence_snapshot
        ],
        replaced=(await db.execute(newest)).scalar_one() != decision.id,
        **letter.model_dump(include={"expires_at", "answer", "answered_at", "reply", "replied_by_name", "replied_at"}),
    )


@router.post("/open", response_model=OpenLetter, dependencies=[Depends(limit_by_address)], summary="Read the decision about you")
async def open_letter(data: Code, db: Db) -> OpenLetter:
    letter, *rest = await _opened(db, data.code)
    if letter.first_opened_at is None:
        letter.first_opened_at = now()
        await db.commit()
    return await _shown(db, letter, *rest)


@router.post("/answer", response_model=OpenLetter, dependencies=[Depends(limit_by_address)], summary="Answer the decision, once")
async def answer(data: Answer, db: Db) -> OpenLetter:
    letter, decision, candidate, job = await _opened(db, data.code, lock=True)
    if letter.answer is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "You already answered. Your first answer is kept.")
    letter.answer, letter.answered_at = data.answer, now()
    db.add(
        Notification(
            tenant_id=letter.tenant_id,
            user_id=letter.created_by,
            type="info",
            title=f"{candidate.full_name} answered a decision",
            message=f"About the job {job.title}. Read the answer and reply under your name.",
            link=f"/dashboard/reviews/{decision.application_id}",
        )
    )
    await db.commit()
    return await _shown(db, letter, decision, candidate, job)
