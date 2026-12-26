"""What a person chose to show, to whom, until when, and who opened it."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, ForeignKey, String
from sqlmodel import Field, SQLModel


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _new_id() -> str:
    return str(uuid.uuid4())


class ClaimShare(SQLModel, table=True):
    __tablename__ = "claim_shares"

    id: str = Field(default_factory=_new_id, primary_key=True)
    tenant_id: str = Field(index=True)
    owner_user_id: str = Field(index=True)
    recipient: str = Field(max_length=200)  # the owner's own note; nobody checks it
    #: SHA-256 of the code. The code itself is shown once and never stored.
    code_hash: str = Field(max_length=64, unique=True)
    show_quotes: bool = False
    created_at: datetime = Field(default_factory=_now)
    expires_at: datetime
    revoked_at: datetime | None = None


class ClaimShareItem(SQLModel, table=True):
    """Points at the claim, not at a copy: a claim the owner rejects or deletes is gone for the reader too."""

    __tablename__ = "claim_share_items"

    share_id: str = Field(sa_column=Column(String, ForeignKey("claim_shares.id", ondelete="CASCADE"), primary_key=True))
    claim_id: str = Field(sa_column=Column(String, ForeignKey("resume_claims.id", ondelete="CASCADE"), primary_key=True, index=True))


class ClaimShareView(SQLModel, table=True):
    __tablename__ = "claim_share_views"

    id: str = Field(default_factory=_new_id, primary_key=True)
    share_id: str = Field(sa_column=Column(String, ForeignKey("claim_shares.id", ondelete="CASCADE"), nullable=False, index=True))
    viewer_tenant_id: str
    viewer_user_id: str
    viewer_name: str
    workspace_name: str | None = None
    viewed_at: datetime = Field(default_factory=_now)
