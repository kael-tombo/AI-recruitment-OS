"""Access rules for assessment sessions.

Sessions are private to the tenant that created them and to the participant
who owns them. Cross-tenant access must look like the resource does not exist
so that no metadata (titles, status, timing) leaks.

These helpers are pure Python so they can be unit-tested without FastAPI.
"""
from __future__ import annotations

from typing import Any


class SessionAccessDenied(Exception):
    """Raised when a caller may not read or change a session."""

    def __init__(self, *, cross_tenant: bool) -> None:
        super().__init__("Session access denied")
        self.cross_tenant = cross_tenant


def check_session_access(
    session: dict[str, Any] | None,
    *,
    tenant_id: str,
    user_id: str | None,
    allow_tenant_staff: bool = False,
) -> dict[str, Any]:
    """Return the session when the caller may access it, else raise.

    A different tenant gets a denial that callers should map to 404. A member
    of the same tenant who is not the owner gets 403 unless they are staff
    (recruiter/interviewer) reviewing the session.
    """
    if session is None:
        raise SessionAccessDenied(cross_tenant=False)

    if not tenant_id or session.get("tenant_id") != tenant_id:
        raise SessionAccessDenied(cross_tenant=True)

    owner = session.get("user_id")
    if owner and user_id and owner != user_id and not allow_tenant_staff:
        raise SessionAccessDenied(cross_tenant=False)

    return session
