"""A customer workspace: its name, its plan and its status."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Tenant(SQLModel, table=True):
    """A workspace without a row is on the free plan: accounts are older than this table."""

    __tablename__ = "tenants"

    id: str = Field(primary_key=True)
    name: str = Field(max_length=255)
    slug: str = Field(max_length=100, unique=True)
    plan: str = Field(default="free", max_length=40)
    status: str = Field(default="active", max_length=20)
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)
