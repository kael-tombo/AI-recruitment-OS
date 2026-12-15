"""A message left by a visitor on the public contact page."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, Text
from sqlmodel import Field, SQLModel


class ContactRequest(SQLModel, table=True):
    """Belongs to no tenant: the sender has no account. Operators read it."""

    __tablename__ = "contact_requests"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    name: str = Field(max_length=120)
    email: str = Field(max_length=254, index=True)
    organization: str | None = Field(default=None, max_length=160)
    intent: str = Field(max_length=40)
    message: str = Field(sa_column=Column(Text, nullable=False))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc).replace(tzinfo=None), index=True)
