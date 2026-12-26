"""Resume intelligence: documents, AI extractions, claims and erasure debts.

A claim keeps its provenance for life: what the model said, the exact words in
the document that support it, and what the candidate decided.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from sqlalchemy import JSON, Column, LargeBinary, Text, UniqueConstraint
from sqlmodel import Field as SQLField
from sqlmodel import SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _new_id() -> str:
    return str(uuid.uuid4())


class TextStatus(str, Enum):
    EXTRACTED = "extracted"
    NO_TEXT = "no_text"  # opens fine but has no text layer, usually a scan


class ExtractionStatus(str, Enum):
    QUEUED = "queued"  # recorded here, not yet accepted by CENTRAL-BRAIN
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


ACTIVE_EXTRACTION = (ExtractionStatus.QUEUED.value, ExtractionStatus.RUNNING.value)


class EvidenceStatus(str, Enum):
    QUOTED = "quoted"  # the quote is in the document and names the claim
    INFERRED = "inferred"  # the quote is in the document but does not name the claim
    UNSUPPORTED = "unsupported"  # the quote is not in the document


class ReviewStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    CORRECTED = "corrected"
    REJECTED = "rejected"


class ResumeDocument(SQLModel, table=True):
    __tablename__ = "resume_documents"
    __table_args__ = (UniqueConstraint("tenant_id", "owner_user_id", "sha256", name="uq_resume_owner_content"),)

    id: str = SQLField(default_factory=_new_id, primary_key=True)
    tenant_id: str = SQLField(index=True)
    owner_user_id: str = SQLField(index=True)
    file_name: str
    content_type: str
    size_bytes: int
    sha256: str
    content: bytes = SQLField(sa_column=Column(LargeBinary, nullable=False))
    text: str = SQLField(sa_column=Column(Text, nullable=False))
    text_status: str
    created_at: datetime = SQLField(default_factory=_utcnow)


class ResumeExtraction(SQLModel, table=True):
    """AIROS' own record of the task. The run's state stays in CENTRAL-BRAIN."""

    __tablename__ = "resume_extractions"

    id: str = SQLField(default_factory=_new_id, primary_key=True)
    tenant_id: str = SQLField(index=True)
    document_id: str = SQLField(index=True, foreign_key="resume_documents.id")
    requested_by: str
    consented_at: datetime
    status: str = SQLField(default=ExtractionStatus.QUEUED.value, index=True)
    workflow_id: str
    workflow_version: int
    brain_run_id: str | None = SQLField(default=None, index=True, unique=True)
    error: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float | None = None  # None: unknown, never zero
    last_checked_at: datetime | None = None
    waiting_until: datetime | None = None  # the platform postponed the run
    created_at: datetime = SQLField(default_factory=_utcnow)
    finished_at: datetime | None = None


class ResumeClaim(SQLModel, table=True):
    __tablename__ = "resume_claims"

    id: str = SQLField(default_factory=_new_id, primary_key=True)
    tenant_id: str = SQLField(index=True)
    owner_user_id: str = SQLField(index=True)
    document_id: str = SQLField(index=True, foreign_key="resume_documents.id")
    extraction_id: str = SQLField(index=True, foreign_key="resume_extractions.id")
    position: int
    kind: str
    label: str  # as extracted; never overwritten
    organization: str | None = None
    period: str | None = None
    normalized_skill: str | None = None
    #: From ``shared/skills/standard_names.py``. None: not a skill, or read before this existed.
    skill_match: dict[str, Any] | None = SQLField(default=None, sa_column=Column(JSON(none_as_null=True), nullable=True))
    quote: str
    evidence_status: str
    review_status: str = ReviewStatus.PENDING.value
    corrected_label: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime = SQLField(default_factory=_utcnow)


class BrainWebhookReceipt(SQLModel, table=True):
    """Webhooks arrive at least once. The primary key makes a repeat a no-op."""

    __tablename__ = "brain_webhook_receipts"

    event_id: str = SQLField(primary_key=True)
    run_id: str = SQLField(index=True)
    event_type: str
    received_at: datetime = SQLField(default_factory=_utcnow)


class BrainErasureObligation(SQLModel, table=True):
    """A copy of deleted personal data that still exists in CENTRAL-BRAIN.

    The platform has no run-deletion endpoint, so the debt is written down
    instead of telling the candidate that every copy is gone.
    """

    __tablename__ = "brain_erasure_obligations"

    id: str = SQLField(default_factory=_new_id, primary_key=True)
    tenant_id: str = SQLField(index=True)
    brain_run_id: str = SQLField(unique=True)
    requested_at: datetime = SQLField(default_factory=_utcnow)
    fulfilled_at: datetime | None = None
