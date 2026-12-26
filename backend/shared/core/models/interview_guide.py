"""The questions for a job. A model may draft them; a person approves them by name."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, Column, ForeignKey, String
from sqlmodel import Field, SQLModel

from shared.core.models.resume_intelligence import ExtractionStatus


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class InterviewGuide(SQLModel, table=True):
    """``status`` is the state of the AI run. A guide written by hand starts as succeeded.

    Not approved: a draft. Approved: fixed for good, until a newer one retires it.
    """

    __tablename__ = "interview_guides"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    tenant_id: str = Field(index=True)
    job_id: str = Field(sa_column=Column(String, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True))
    origin: str = Field(max_length=10)  # "ai" or "person"
    language: str = Field(max_length=2)
    #: The job's criteria when the draft was asked for.
    criteria: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    questions: list[dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    requested_by: str
    requested_by_name: str
    edited_by_name: str | None = None

    status: str = Field(default=ExtractionStatus.QUEUED.value, index=True)
    workflow_id: str | None = None
    workflow_version: int | None = None
    brain_run_id: str | None = Field(default=None, index=True, unique=True)
    error: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float | None = None  # None: unknown, never zero
    last_checked_at: datetime | None = None
    waiting_until: datetime | None = None  # the platform postponed the run
    created_at: datetime = Field(default_factory=_now)
    finished_at: datetime | None = None

    version: int | None = None  # given at approval
    approved_by: str | None = None
    approved_by_name: str | None = None
    approved_at: datetime | None = None
    retired_at: datetime | None = None
