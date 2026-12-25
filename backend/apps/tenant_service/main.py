"""Workspaces: name, plan, status, usage and limits.

A customer's admin can rename the workspace. The plan and the status decide what
the customer may use, so only the platform operator changes them.
"""
from __future__ import annotations

import math
import uuid
from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from apps.billing_service.plans import get_plan
from shared.auth import require_admin, require_tenant_id
from shared.auth.dependencies import require_authenticated_user, require_role
from shared.core.database import get_db_dependency
from shared.core.models.identity import User
from shared.core.models.tenant import Tenant
from shared.core.withheld import withheld
from shared.tenants import TenantManager


class TenantCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="Organization name")
    slug: str = Field(..., min_length=1, max_length=100, description="URL-friendly identifier")
    plan: str = Field(default="free", description="Subscription plan")


class TenantUpdateRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255, description="Organization name")
    plan: str | None = Field(None, description="Subscription plan. Operator only")
    status: Literal["active", "suspended", "deleted"] | None = Field(None, description="Operator only")


class TenantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    plan: str
    status: str
    created_at: datetime
    updated_at: datetime


class HealthResponse(BaseModel):
    status: str = "healthy"
    service: str = "tenant"


router = APIRouter()
_Db = Depends(get_db_dependency)


def _is_operator(user: dict[str, Any]) -> bool:
    return user.get("role") == "super_admin"


def tenant_scope(
    user: dict = Depends(require_authenticated_user),
    tenant_id: str = Depends(require_tenant_id),
) -> str | None:
    """The only tenant the caller may touch, or None for the platform operator."""
    return None if _is_operator(user) else tenant_id


def _known_plan(plan: str) -> None:
    if not get_plan(plan):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Unknown plan '{plan}'")


async def _visible(tenant_id: str, scope: str | None, db: AsyncSession) -> Tenant:
    """The caller's own workspace, or any stored one for the operator. 404 for anyone else."""
    if scope is not None:
        if tenant_id != scope:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Tenant not found")
        return await TenantManager(db).get_tenant(tenant_id)
    tenant = await db.get(Tenant, tenant_id)
    if tenant is None:
        # An account can be older than the table. The operator must still be able to set its plan.
        if await _accounts(tenant_id, db) == 0:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Tenant not found")
        tenant = await TenantManager(db).get_tenant(tenant_id)
    return tenant


async def _accounts(tenant_id: str, db: AsyncSession) -> int:
    return (await db.execute(select(func.count()).select_from(User).where(User.tenant_id == tenant_id))).scalar_one()


async def _save(tenant: Tenant, db: AsyncSession) -> TenantRead:
    db.add(tenant)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "This identifier is already used") from exc
    return TenantRead.model_validate(tenant)


async def _update(tenant: Tenant, data: TenantUpdateRequest, user: dict[str, Any], db: AsyncSession) -> TenantRead:
    changes = data.model_dump(exclude_none=True)
    if not _is_operator(user) and changes.keys() & {"plan", "status"}:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the platform operator can change the plan or the status")
    if data.plan is not None:
        _known_plan(data.plan)
    for field, value in changes.items():
        setattr(tenant, field, value)
    tenant.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    return await _save(tenant, db)


@router.get("/health", response_model=HealthResponse, tags=["Tenants"])
async def health():
    return HealthResponse()


# ── The caller's own workspace. Declared before /{tenant_id}, which would match "current". ──


@router.get("/current", response_model=TenantRead, tags=["Tenants"], summary="Get current tenant")
async def get_current_tenant(tenant_id: str = Depends(require_tenant_id), db: AsyncSession = _Db):
    return await TenantManager(db).get_tenant(tenant_id)


@router.put("/current", response_model=TenantRead, tags=["Tenants"], summary="Update current tenant (admin only)")
async def update_current_tenant(
    data: TenantUpdateRequest,
    tenant_id: str = Depends(require_tenant_id),
    admin: dict = Depends(require_admin),
    db: AsyncSession = _Db,
):
    return await _update(await TenantManager(db).get_tenant(tenant_id), data, admin, db)


@router.get("/current/usage", tags=["Tenants"], summary="Count the workspace's users, candidates and jobs")
async def get_current_usage(tenant_id: str = Depends(require_tenant_id), db: AsyncSession = _Db):
    return {"tenant_id": tenant_id, **await TenantManager(db).get_usage(tenant_id)}


@router.get("/current/limits", tags=["Tenants"], summary="Plan limits, usage and what is left (-1: no limit)")
async def get_current_limits(tenant_id: str = Depends(require_tenant_id), db: AsyncSession = _Db):
    manager = TenantManager(db)
    plan = await manager.get_plan(tenant_id)
    limits = await manager.get_limits(tenant_id)
    usage = await manager.get_usage(tenant_id)
    return {
        "tenant_id": tenant_id,
        "plan_id": plan["id"],
        "plan_name": plan["name"],
        "limits": {r: -1 if math.isinf(limit) else limit for r, limit in limits.items()},
        "usage": usage,
        "remaining": {r: -1 if math.isinf(limit) else max(0, limit - usage[r]) for r, limit in limits.items()},
    }


# ── Any workspace, for the operator; the caller's own by id for everyone else ──


@router.get("/", tags=["Tenants"], summary="List tenants")
async def list_tenants(scope: str | None = Depends(tenant_scope), db: AsyncSession = _Db):
    if scope is not None:
        items = [await TenantManager(db).get_tenant(scope)]
    else:
        items = (await db.execute(select(Tenant).order_by(Tenant.created_at.desc()))).scalars().all()
    return {"data": [TenantRead.model_validate(t) for t in items], "total": len(items)}


@router.post("/", tags=["Tenants"], summary="Create tenant")
async def create_tenant(
    data: TenantCreateRequest,
    _operator: dict = Depends(require_role("super_admin")),
    db: AsyncSession = _Db,
):
    _known_plan(data.plan)
    tenant = await _save(Tenant(id=f"t_{uuid.uuid4().hex[:12]}", **data.model_dump()), db)
    return {"id": tenant.id, "name": tenant.name, "slug": tenant.slug, "plan": tenant.plan, "created": True}


@router.get("/{tenant_id}", response_model=TenantRead, tags=["Tenants"], summary="Get tenant details")
async def get_tenant(tenant_id: str, scope: str | None = Depends(tenant_scope), db: AsyncSession = _Db):
    return await _visible(tenant_id, scope, db)


@router.put("/{tenant_id}", tags=["Tenants"], summary="Update tenant")
async def update_tenant(
    tenant_id: str,
    data: TenantUpdateRequest,
    scope: str | None = Depends(tenant_scope),
    admin: dict = Depends(require_admin),
    db: AsyncSession = _Db,
):
    await _update(await _visible(tenant_id, scope, db), data, admin, db)
    return {"id": tenant_id, "updated": True}


@router.delete("/{tenant_id}", tags=["Tenants"], summary="Delete an empty tenant")
async def delete_tenant(
    tenant_id: str,
    _operator: dict = Depends(require_role("super_admin")),
    db: AsyncSession = _Db,
):
    """Refused while accounts exist: this removes the record, not the customer's data."""
    if await _accounts(tenant_id, db):
        raise HTTPException(status.HTTP_409_CONFLICT, "This workspace still has accounts")
    tenant = await db.get(Tenant, tenant_id)
    if tenant is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tenant not found")
    await db.delete(tenant)
    await db.commit()
    return {"id": tenant_id, "deleted": True}


# ── Withheld ──


def _own(tenant_id: str, scope: str | None = Depends(tenant_scope)) -> None:
    if scope is not None and tenant_id != scope:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tenant not found")


_SETTINGS_REASON = "No part of AIROS reads these settings, so changing one had no effect."


@router.get("/{tenant_id}/settings", dependencies=[Depends(_own)], tags=["Tenants"], summary="Get tenant settings")
async def get_tenant_settings(tenant_id: str):
    withheld("tenant_settings", _SETTINGS_REASON)


@router.put("/{tenant_id}/settings", dependencies=[Depends(require_admin), Depends(_own)], tags=["Tenants"], summary="Update tenant settings")
async def update_tenant_settings(tenant_id: str):
    withheld("tenant_settings", _SETTINGS_REASON)


@router.get("/{tenant_id}/branding", dependencies=[Depends(_own)], tags=["Tenants"], summary="Get tenant branding")
async def get_branding(tenant_id: str):
    withheld("tenant_branding", _SETTINGS_REASON)


@router.put("/{tenant_id}/branding", dependencies=[Depends(require_admin), Depends(_own)], tags=["Tenants"], summary="Update tenant branding")
async def update_branding(tenant_id: str):
    withheld("tenant_branding", _SETTINGS_REASON)


@router.get("/{tenant_id}/usage", dependencies=[Depends(_own)], tags=["Tenants"], summary="Get tenant usage")
async def get_tenant_usage(tenant_id: str):
    withheld("tenant_usage", "Usage by tenant id is not measured. Use /tenants/current/usage.")


@router.get("/{tenant_id}/usage/history", dependencies=[Depends(_own)], tags=["Tenants"], summary="Get tenant usage history")
async def get_tenant_usage_history(tenant_id: str):
    withheld("tenant_usage_history", "AIROS does not record usage over time yet.")
