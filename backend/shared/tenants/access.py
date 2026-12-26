"""Whether a workspace may use AIROS. The platform operator suspends one by its status."""
from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from shared.core import database
from shared.core.models.tenant import Tenant

SUSPENDED = {"code": "workspace_suspended", "message": "This workspace is suspended. Contact AIROS support."}


async def is_suspended(db: AsyncSession, tenant_id: str | None, role: Any) -> bool:
    """The operator is never locked out: someone has to be able to lift a suspension."""
    if not tenant_id or role == "super_admin":
        return False
    tenant = await db.get(Tenant, tenant_id)
    return tenant is not None and tenant.status != "active"


async def claims_suspended(claims: dict[str, Any]) -> bool:
    """For the API boundary and the sockets, which run outside a request's database session.

    Read each time and not cached: a suspension then holds at once, on every server.
    """
    async with database.async_session_factory() as db:
        return await is_suspended(db, claims.get("tenant_id"), claims.get("role"))
