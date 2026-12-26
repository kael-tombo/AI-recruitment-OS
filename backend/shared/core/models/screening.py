"""Scores from the withheld screening service. Nothing writes them; old rows must stay erasable."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class ScreeningResult(SQLModel, table=True):
    __tablename__ = "screening_results"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    tenant_id: str = Field(index=True)
    candidate_id: str = Field(index=True)
    job_id: str = Field(index=True)

    score: float
    recommendation: str
    strengths: str = "[]"
    concerns: str = "[]"
    skills_match: str = "{}"

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
