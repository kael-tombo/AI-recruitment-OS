"""The written transcript of an interview, kept only while the candidate agrees."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, ForeignKey, String, Text, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import Field, SQLModel

from shared.core.models.review import ApplicationEvidence


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class InterviewTranscript(SQLModel, table=True):
    """The question put to the candidate, their answer, and the text. At most one for each interview."""

    __tablename__ = "interview_transcripts"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    tenant_id: str = Field(index=True)
    interview_id: str = Field(sa_column=Column(String, ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False, unique=True))
    created_by: str
    #: SHA-256 of the code. The code itself is shown once and never stored.
    code_hash: str = Field(max_length=64, unique=True)
    #: Which wording the candidate read. Raise it when the public page asks for something else.
    terms_version: int = 1
    created_at: datetime = Field(default_factory=_now)
    #: Until when they can answer. After a yes the link stays open, so they can always withdraw.
    expires_at: datetime
    agreed: bool | None = None
    answered_at: datetime | None = None
    withdrawn_at: datetime | None = None

    text: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
    text_added_by_name: str | None = None
    text_added_at: datetime | None = None

    @property
    def state(self) -> str:
        if self.withdrawn_at:
            return "withdrawn"
        if self.agreed is not None:
            return "agreed" if self.agreed else "refused"
        return "asked" if self.expires_at > _now() else "expired"


async def erase_text(db: AsyncSession, transcript: InterviewTranscript) -> None:
    """Erase the transcript and every quote taken from it. What a person noted in their own words stays. Does not commit."""
    await db.execute(
        update(ApplicationEvidence).where(ApplicationEvidence.transcript_id == transcript.id).values(quote=None, transcript_id=None)
    )
    transcript.text = transcript.text_added_by_name = transcript.text_added_at = None
