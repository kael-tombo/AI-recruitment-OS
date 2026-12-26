"""Support tickets and the messages in them."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, Column, ForeignKey, String, Text
from sqlmodel import Field, SQLModel


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class SupportTicket(SQLModel, table=True):
    """Read by its author and by the platform operator, not by the author's colleagues."""

    __tablename__ = "support_tickets"

    id: str = Field(default_factory=lambda: f"tkt_{uuid.uuid4().hex}", primary_key=True)
    tenant_id: str = Field(index=True)
    created_by: str = Field(index=True)
    subject: str = Field(max_length=200)
    description: str = Field(sa_column=Column(Text, nullable=False))
    status: str = Field(default="open", max_length=20)
    priority: str = Field(max_length=20)
    category: str = Field(max_length=20)
    assigned_to: str | None = None
    details: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now, index=True)
    closed_at: datetime | None = None


class SupportMessage(SQLModel, table=True):
    __tablename__ = "support_messages"

    id: str = Field(default_factory=lambda: f"msg_{uuid.uuid4().hex}", primary_key=True)
    ticket_id: str = Field(
        sa_column=Column(String, ForeignKey("support_tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    )
    author: str
    is_staff: bool = False
    body: str = Field(sa_column=Column(Text, nullable=False))
    attachments: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    created_at: datetime = Field(default_factory=_now)
