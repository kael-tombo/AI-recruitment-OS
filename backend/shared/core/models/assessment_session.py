"""Durable assessment session state.

A session used to live in a dictionary, so a restart lost it and a second
worker could not see it. It is a row now. Tenant and owner are columns, not
fields a caller sends.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlmodel import Field as SQLField, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AssessmentSession(SQLModel, table=True):
    __tablename__ = "assessment_sessions"

    id: str = SQLField(default_factory=lambda: f"ppe_{uuid.uuid4().hex[:12]}", primary_key=True)
    tenant_id: str = SQLField(index=True)
    user_id: str = SQLField(index=True)
    problem_id: str
    language: str = "python"
    status: str = "created"
    hints_used: int = 0
    code_submissions: int = 0
    # No result is written until a verified isolated runner exists.
    tests_passed: int | None = None
    tests_total: int | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime = SQLField(default_factory=_utcnow)
