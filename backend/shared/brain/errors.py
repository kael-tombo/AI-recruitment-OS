"""What can go wrong between AIROS and CENTRAL-BRAIN, by what to do about it."""
from __future__ import annotations

from typing import Any


class BrainError(RuntimeError):
    """Base class. ``status`` is the platform's HTTP status when there was one."""

    def __init__(self, message: str, *, status: int | None = None, details: Any = None) -> None:
        super().__init__(message)
        self.status = status
        self.details = details


class BrainUnavailable(BrainError):
    """Not configured, unreachable, timed out or 5xx. Safe to retry with the same key."""


class BrainRejected(BrainError):
    """The platform refused the request (4xx). Retrying unchanged cannot succeed."""


class BrainConflict(BrainRejected):
    """409: a definition version already exists with different content."""


class BrainHeld(BrainError):
    """423: an operator placed a hold on this tenant. Wait for its release."""
