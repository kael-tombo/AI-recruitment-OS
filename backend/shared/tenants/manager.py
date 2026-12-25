"""What a workspace may do (its plan) and what it uses now (counted rows)."""
from __future__ import annotations

import math
from typing import Any

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.billing_service.plans import get_plan
from shared.core.models.candidate import Candidate
from shared.core.models.identity import User, UserRole, UserStatus
from shared.core.models.recruitment import Job
from shared.core.models.tenant import Tenant

DEFAULT_PLAN_ID = "free"
_COUNTED = {"users": User, "candidates": Candidate, "jobs": Job}
# A seat is a staff account that can sign in. Removing a member suspends the account, which frees the seat.
_SEAT = (User.role != UserRole.CANDIDATE, User.status.in_([UserStatus.ACTIVE, UserStatus.PENDING]))


class QuotaExceededError(PermissionError):
    """Raised when adding a resource would push a tenant over its plan."""

    def __init__(self, tenant_id: str, resource: str, *, used: int, limit: int) -> None:
        self.tenant_id = tenant_id
        self.resource = resource
        self.used = used
        self.limit = limit
        super().__init__(f"Quota exceeded for tenant '{tenant_id}': {resource} used={used} limit={limit}")

    @property
    def detail(self) -> dict[str, Any]:
        """What the API answers, with a sentence that a screen can show."""
        noun = "members" if self.resource == "users" else self.resource
        return {
            "code": "quota_exceeded",
            "resource": self.resource,
            "used": self.used,
            "limit": self.limit,
            "message": f"Your plan allows {self.limit} {noun} and this workspace has {self.used}.",
        }


class TenantManager:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get_tenant(self, tenant_id: str) -> Tenant:
        """The workspace. One without a row gets the defaults, and nothing is stored by reading."""
        stored = await self._db.get(Tenant, tenant_id)
        return stored or Tenant(id=tenant_id, name=tenant_id, slug=tenant_id[:100], plan=DEFAULT_PLAN_ID)

    async def _count(self, tenant_id: str, resource: str) -> int:
        model = _COUNTED[resource]
        count = select(func.count()).select_from(model).where(model.tenant_id == tenant_id)
        if model is User:
            count = count.where(*_SEAT)
        return (await self._db.execute(count)).scalar_one()

    async def get_usage(self, tenant_id: str) -> dict[str, int]:
        return {resource: await self._count(tenant_id, resource) for resource in _COUNTED}

    async def get_plan(self, tenant_id: str) -> dict[str, Any]:
        tenant = await self.get_tenant(tenant_id)
        return get_plan(tenant.plan) or get_plan(DEFAULT_PLAN_ID)

    async def get_limits(self, tenant_id: str) -> dict[str, float]:
        """The limit for each counted resource; ``math.inf`` when the plan has none."""
        limits = (await self.get_plan(tenant_id))["limits"]
        return {r: math.inf if limits.get(r, -1) < 0 else limits[r] for r in _COUNTED}

    async def get_room(self, tenant_id: str, resource: str) -> float:
        """How many more the plan allows; ``math.inf`` when it has no limit."""
        limit = (await self.get_limits(tenant_id))[resource]
        return limit if math.isinf(limit) else max(0, limit - await self._count(tenant_id, resource))

    async def check_quota(self, tenant_id: str, resource: str, *, additional: int = 1) -> None:
        """Raise :class:`QuotaExceededError` when the plan has no room for ``additional`` more."""
        if resource not in _COUNTED:
            raise ValueError(f"Unknown resource '{resource}'. Valid: {sorted(_COUNTED)}")
        limit = (await self.get_limits(tenant_id))[resource]
        if math.isinf(limit):
            return
        used = await self._count(tenant_id, resource)
        if used + additional > limit:
            raise QuotaExceededError(tenant_id, resource, used=used, limit=int(limit))


async def require_room(db: AsyncSession, tenant_id: str, resource: str) -> None:
    """Refuse with 402 when the plan has no room for one more. Call it before every insert of a counted record."""
    try:
        await TenantManager(db).check_quota(tenant_id, resource)
    except QuotaExceededError as exc:
        raise HTTPException(status_code=402, detail=exc.detail) from exc
