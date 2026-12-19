"""What a person saw about an applicant, and what a person decided."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, Column, ForeignKey, String, Text, delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import Field, SQLModel

from shared.core.models.application import Application, ApplicationStage

#: Nobody enters or leaves these stages without a recorded decision.
DECISION_STAGES = frozenset({ApplicationStage.OFFER, ApplicationStage.HIRED, ApplicationStage.REJECTED})


def needs_decision(current: ApplicationStage | str, target: ApplicationStage | str) -> bool:
    current, target = ApplicationStage(current), ApplicationStage(target)
    return current != target and bool({current, target} & DECISION_STAGES)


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


async def erase_applications(db: AsyncSession, tenant_id: str, *conditions: Any) -> None:
    """Erase applications with everything written about them. Does not commit."""
    ids = list((await db.execute(select(Application.id).where(Application.tenant_id == tenant_id, *conditions))).scalars())
    if not ids:
        return
    for table in (ApplicationEvidence, HiringDecision):
        await db.execute(delete(table).where(table.application_id.in_(ids)))
    await db.execute(delete(Application).where(Application.id.in_(ids)))
