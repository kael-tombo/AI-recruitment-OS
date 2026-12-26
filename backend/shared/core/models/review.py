"""What a person saw about an applicant, and what a person decided."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, Column, ForeignKey, String, Text, delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import Field, SQLModel

from shared.core.models.application import Application, ApplicationStage
from shared.core.models.candidate import Candidate, CandidateStatus
from shared.core.models.notification import Notification

#: Nobody enters or leaves these stages without a recorded decision.
DECISION_STAGES = frozenset({ApplicationStage.OFFER, ApplicationStage.HIRED, ApplicationStage.REJECTED})


def needs_decision(current: ApplicationStage | str, target: ApplicationStage | str) -> bool:
    current, target = ApplicationStage(current), ApplicationStage(target)
    return current != target and bool({current, target} & DECISION_STAGES)


#: The same rule for the one status shown next to a candidate's name.
DECISION_STATUSES = frozenset({CandidateStatus.OFFER, CandidateStatus.HIRED, CandidateStatus.REJECTED})

_REOPENED = (
    (ApplicationStage.INTERVIEW, CandidateStatus.INTERVIEWING),
    (ApplicationStage.SCREENING, CandidateStatus.SCREENING),
)


def status_from_stages(current: CandidateStatus | str, stages: set[ApplicationStage]) -> CandidateStatus:
    """The status that the applications support. An open status set by hand is kept."""
    current = CandidateStatus(current)
    if ApplicationStage.HIRED in stages:
        return CandidateStatus.HIRED
    if ApplicationStage.OFFER in stages:
        return CandidateStatus.OFFER
    if stages == {ApplicationStage.REJECTED}:
        return CandidateStatus.REJECTED
    if current not in DECISION_STATUSES:
        return current
    return next((status for stage, status in _REOPENED if stage in stages), CandidateStatus.NEW)


async def _stages(db: AsyncSession, candidate: Candidate) -> set[ApplicationStage]:
    rows = await db.execute(
        select(Application.stage).where(
            Application.tenant_id == candidate.tenant_id, Application.candidate_id == candidate.id
        )
    )
    return {ApplicationStage(stage) for stage in rows.scalars()}


async def status_needs_decision(db: AsyncSession, candidate: Candidate, target: CandidateStatus | str) -> bool:
    """True when setting this status by hand would claim or undo a hiring decision.

    An old offer, hire or rejection that no application supports can be corrected.
    """
    current, target = CandidateStatus(candidate.status), CandidateStatus(target)
    if current == target:
        return False
    if target in DECISION_STATUSES:
        return True
    return current in DECISION_STATUSES and status_from_stages(current, await _stages(db, candidate)) in DECISION_STATUSES


async def sync_candidate_status(db: AsyncSession, candidate: Candidate) -> None:
    """Make the status follow the applications. Call after a flush. Does not commit."""
    status = status_from_stages(candidate.status, await _stages(db, candidate))
    if status != CandidateStatus(candidate.status):
        candidate.status = status
        candidate.updated_at = _now()
        db.add(candidate)


DECISION_REQUIRED = {
    "code": "decision_required",
    "message": "A person must record this decision and its reason in the application review.",
}


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _application_id() -> Any:
    return Column(String, ForeignKey("candidate_applications.id", ondelete="CASCADE"), nullable=False, index=True)


class ApplicationEvidence(SQLModel, table=True):
    """One observation about one criterion of the job. Written by a person."""

    __tablename__ = "application_evidence"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    tenant_id: str = Field(index=True)
    application_id: str = Field(sa_column=_application_id())
    criterion: str = Field(max_length=200)
    source: str = Field(max_length=20)
    supports: bool = True
    excerpt: str = Field(sa_column=Column(Text, nullable=False))
    #: The candidate's words, checked against the transcript. Erased with it, and never copied into a decision.
    quote: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
    transcript_id: str | None = Field(default=None, index=True)
    author_id: str
    author_name: str
    created_at: datetime = Field(default_factory=_now)


class HiringDecision(SQLModel, table=True):
    """Append-only. The API offers no way to change or remove a decision alone."""

    __tablename__ = "hiring_decisions"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    tenant_id: str = Field(index=True)
    application_id: str = Field(sa_column=_application_id())
    from_stage: str = Field(max_length=20)
    to_stage: str = Field(max_length=20)
    reason: str = Field(sa_column=Column(Text, nullable=False))
    decided_by: str
    decided_by_name: str
    # The criteria and evidence as they were when the person decided.
    evidence_snapshot: list[dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    created_at: datetime = Field(default_factory=_now, index=True)


class DecisionLetter(SQLModel, table=True):
    """A decision opened for the person it is about, and what they answered.

    At most one for each decision. It points at the record and copies none of it.
    """

    __tablename__ = "decision_letters"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    tenant_id: str = Field(index=True)
    decision_id: str = Field(
        sa_column=Column(String, ForeignKey("hiring_decisions.id", ondelete="CASCADE"), nullable=False, unique=True)
    )
    created_by: str
    #: SHA-256 of the code. The code itself is shown once and never stored.
    code_hash: str = Field(max_length=64, unique=True)
    created_at: datetime = Field(default_factory=_now)
    expires_at: datetime
    revoked_at: datetime | None = None
    first_opened_at: datetime | None = None

    answer: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
    answered_at: datetime | None = None
    reply: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
    replied_by_name: str | None = None
    replied_at: datetime | None = None


async def erase_applications(db: AsyncSession, tenant_id: str, *conditions: Any) -> None:
    """Erase applications with everything written about them, and update the status of the people. Does not commit."""
    found = await db.execute(select(Application.id, Application.candidate_id).where(Application.tenant_id == tenant_id, *conditions))
    people = dict(found.tuples().all())
    if not people:
        return
    ids = list(people)
    decisions = select(HiringDecision.id).where(HiringDecision.application_id.in_(ids))
    await db.execute(delete(DecisionLetter).where(DecisionLetter.decision_id.in_(decisions)))
    # A notification about an application names the person.
    links = [f"/dashboard/reviews/{id_}" for id_ in ids]
    await db.execute(delete(Notification).where(Notification.tenant_id == tenant_id, Notification.link.in_(links)))
    for table in (ApplicationEvidence, HiringDecision):
        await db.execute(delete(table).where(table.application_id.in_(ids)))
    await db.execute(delete(Application).where(Application.id.in_(ids)))
    candidates = await db.execute(select(Candidate).where(Candidate.tenant_id == tenant_id, Candidate.id.in_(set(people.values()))))
    for candidate in candidates.scalars().all():
        await sync_candidate_status(db, candidate)
