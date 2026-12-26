"""The database keeps UTC times without a zone."""
from __future__ import annotations

from datetime import datetime, timezone


def to_stored_utc(value: datetime | str) -> datetime:
    """A time with a zone is converted. A time without one is taken as UTC."""
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value.astimezone(timezone.utc).replace(tzinfo=None) if value.tzinfo else value
