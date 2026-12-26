"""Whether a person who holds a valid token may still use AIROS.

A token says who signed in, up to 30 minutes ago. Since then the account can be
erased or switched off, and the platform operator can suspend the workspace.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.core import database
from shared.core.models.identity import User, UserStatus
from shared.core.models.tenant import Tenant

SUSPENDED = {"code": "workspace_suspended", "message": "This workspace is suspended. Contact AIROS support."}
ACCOUNT_ENDED = "This account no longer has access. Sign in again."


async def is_suspended(db: AsyncSession, tenant_id: str | None, role: Any) -> bool:
    """The operator is never locked out: someone has to be able to lift a suspension."""
    if not tenant_id or role == "super_admin":
        return False
    tenant = await db.get(Tenant, tenant_id)
    return tenant is not None and tenant.status != "active"


async def account_ended(db: AsyncSession, user_id: str) -> bool:
    """The account is erased or switched off. Renewing a session asks for the same."""
    account = (await db.execute(select(User.status, User.deactivated_at).where(User.id == user_id))).first()
    return account is None or account.status != UserStatus.ACTIVE or account.deactivated_at is not None


async def why_refused(claims: dict[str, Any]) -> tuple[int, str | dict[str, str]] | None:
    """The status and the reason to refuse with, or None. For the API boundary and the sockets,
    which run outside a request's database session.

    Read each time and not cached: it then holds at once, on every server. 401 ends the
    session in the browser.
    """
    async with database.async_session_factory() as db:
        if await account_ended(db, claims["sub"]):
            return 401, ACCOUNT_ENDED
        if await is_suspended(db, claims.get("tenant_id"), claims.get("role")):
            return 403, SUSPENDED
    return None
