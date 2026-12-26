"""Workspace members: the staff accounts of one tenant.

Reads and writes the same ``users`` table that sign-in uses. An administrator
adds people and passes them a first password; no invitation email is sent, and
the API says nothing that suggests otherwise.
"""
from __future__ import annotations

import secrets
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from shared.audit import audit
from shared.auth import require_admin, require_member
from shared.core.database import get_db_dependency
from shared.core.models.compliance import AuditEntry
from shared.core.models.identity import APIKey, Session, User, UserRole, UserStatus
from shared.core.security import hash_password
from shared.tenants import require_room

# super_admin runs the platform and is never granted from a workspace.
# A candidate is not a member: their accounts are private.
GrantableRole = Literal["tenant_admin", "recruiter", "hiring_manager", "interviewer"]
MEMBER_ROLES = [UserRole.SUPER_ADMIN, UserRole.TENANT_ADMIN, UserRole.RECRUITER, UserRole.HIRING_MANAGER, UserRole.INTERVIEWER]
ADMIN_ROLES = {UserRole.SUPER_ADMIN, UserRole.TENANT_ADMIN}


def _clean_name(value: str) -> str:
    value = " ".join(value.split())
    if not value:
        raise ValueError("Enter a name")
    return value


class MemberCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=255)
    role: GrantableRole = "recruiter"

    _name = field_validator("full_name")(_clean_name)

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        return value.strip().lower()


class MemberUpdate(BaseModel):
    """The email is absent on purpose: changing it would move the account to someone else."""

    full_name: str | None = Field(None, min_length=1, max_length=255)
    role: GrantableRole | None = None
    status: Literal["active", "suspended"] | None = None

    @field_validator("full_name")
    @classmethod
    def _name(cls, value: str | None) -> str | None:
        return None if value is None else _clean_name(value)


class MemberRead(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    status: str
    tenant_id: str
    created_at: datetime
    last_login_at: datetime | None


class MemberList(BaseModel):
    data: list[MemberRead]
    total: int


class MemberWithPassword(MemberRead):
    temporary_password: str = Field(..., description="Shown once. Only its hash is stored.")


router = APIRouter()


@router.get("/health", tags=["Users"])
async def health() -> dict[str, str]:
    return {"status": "healthy", "service": "user"}


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _read(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role.value,
        "status": user.status.value,
        "tenant_id": user.tenant_id,
        "created_at": user.created_at,
        "last_login_at": user.last_login_at,
    }


def _temporary_password() -> str:
    """Random, and always accepted by the sign-up password rules."""
    return f"{secrets.token_urlsafe(12)}-Aa1"


async def _active_admin(caller: dict = Depends(require_admin), db: AsyncSession = Depends(get_db_dependency)) -> dict:
    """An access token outlives a demotion by up to 30 minutes, so ask the table too."""
    row = await db.get(User, caller["id"])
    if row is not None and (row.status != UserStatus.ACTIVE or row.role not in ADMIN_ROLES):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Your account is no longer an administrator.")
    return caller


async def _member(db: AsyncSession, user_id: str, tenant_id: str | None) -> User:
    user = (
        await db.execute(select(User).where(User.id == user_id, User.tenant_id == tenant_id, User.role.in_(MEMBER_ROLES)))
    ).scalar_one_or_none()
    if user is None or not tenant_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Member not found")
    return user


async def _editable_member(db: AsyncSession, user_id: str, caller: dict) -> User:
    user = await _member(db, user_id, caller["tenant_id"])
    if user.role == UserRole.SUPER_ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account runs the platform and is not managed from a workspace.")
    return user


async def _end_access(db: AsyncSession, user_id: str) -> None:
    for table in (Session, APIKey):
        await db.execute(update(table).where(table.user_id == user_id, table.revoked_at.is_(None)).values(revoked_at=_now()))


async def _log(db: AsyncSession, caller: dict, action: str, user_id: str, **details: str) -> None:
    await audit(
        db,
        tenant_id=caller["tenant_id"],
        action=action,
        resource_type="user",
        resource_id=user_id,
        actor_id=caller["id"],
        actor_email=caller.get("email"),
        details=details,
    )


@router.get("/", response_model=MemberList, tags=["Users"], summary="List the members of your workspace")
async def list_members(caller: dict = Depends(require_member), db: AsyncSession = Depends(get_db_dependency)):
    if not caller["tenant_id"]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Token missing tenant_id claim")
    rows = await db.execute(
        select(User).where(User.tenant_id == caller["tenant_id"], User.role.in_(MEMBER_ROLES)).order_by(User.full_name, User.id)
    )
    data = [_read(user) for user in rows.scalars()]
    return {"data": data, "total": len(data)}


@router.post("/", response_model=MemberWithPassword, tags=["Users"], summary="Add a member and get their first password")
async def add_member(data: MemberCreate, caller: dict = Depends(_active_admin), db: AsyncSession = Depends(get_db_dependency)):
    if not caller["tenant_id"]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Token missing tenant_id claim")
    taken = HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.")
    if (await db.execute(select(User.id).where(User.email == data.email))).first():
        raise taken
    await require_room(db, caller["tenant_id"], "users")
    password = _temporary_password()
    user = User(
        tenant_id=caller["tenant_id"],
        email=data.email,
        full_name=data.full_name,
        role=UserRole(data.role),
        hashed_password=hash_password(password),
    )
    db.add(user)
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise taken
    await _log(db, caller, "user.member_added", user.id, role=data.role)
    await db.commit()
    return {**_read(user), "temporary_password": password}


@router.get("/{user_id}", response_model=MemberRead, tags=["Users"], summary="Get a member")
async def get_member(user_id: str, caller: dict = Depends(require_member), db: AsyncSession = Depends(get_db_dependency)):
    return _read(await _member(db, user_id, caller["tenant_id"]))


@router.put("/{user_id}", response_model=MemberRead, tags=["Users"], summary="Change a member's name, role or access")
async def update_member(
    user_id: str, data: MemberUpdate, caller: dict = Depends(_active_admin), db: AsyncSession = Depends(get_db_dependency)
):
    user = await _editable_member(db, user_id, caller)
    role = UserRole(data.role) if data.role else user.role
    new_status = UserStatus(data.status) if data.status else user.status
    # Nobody removes their own rights, so a workspace never loses its last administrator.
    if user.id == caller["id"] and (role != user.role or new_status != user.status):
        raise HTTPException(status.HTTP_409_CONFLICT, "Ask another administrator to change your own role or access.")
    if user.status == UserStatus.INACTIVE and data.status:
        raise HTTPException(status.HTTP_409_CONFLICT, "This person closed their account. Only they can open it again.")
    if user.status == UserStatus.SUSPENDED and new_status == UserStatus.ACTIVE:
        await require_room(db, user.tenant_id, "users")

    if data.full_name and data.full_name != user.full_name:
        user.full_name = data.full_name
        await _log(db, caller, "user.renamed", user.id)
    if role != user.role:
        await _log(db, caller, "user.role_changed", user.id, before=user.role.value, after=role.value)
        user.role = role
    if new_status != user.status:
        user.status = new_status
        if new_status == UserStatus.SUSPENDED:
            await _end_access(db, user.id)
        await _log(db, caller, "user.suspended" if new_status == UserStatus.SUSPENDED else "user.restored", user.id)
    user.updated_at = _now()
    await db.commit()
    return _read(user)


@router.delete("/{user_id}", response_model=MemberRead, tags=["Users"], summary="Remove a member's access")
async def remove_access(user_id: str, caller: dict = Depends(_active_admin), db: AsyncSession = Depends(get_db_dependency)):
    """The account stays, suspended: decisions and notes must keep the name of the person who wrote them."""
    return await update_member(user_id, MemberUpdate(status="suspended"), caller, db)


@router.post("/{user_id}/password", response_model=MemberWithPassword, tags=["Users"], summary="Give a member a new first password")
async def reset_member_password(user_id: str, caller: dict = Depends(_active_admin), db: AsyncSession = Depends(get_db_dependency)):
    user = await _editable_member(db, user_id, caller)
    if user.id == caller["id"]:
        raise HTTPException(status.HTTP_409_CONFLICT, "Change your own password in Settings.")
    password = _temporary_password()
    user.hashed_password = hash_password(password)
    user.failed_login_attempts = 0
    user.locked_until = None
    user.updated_at = _now()
    await _end_access(db, user.id)
    await _log(db, caller, "user.password_reset", user.id)
    await db.commit()
    return {**_read(user), "temporary_password": password}


@router.get("/{user_id}/activity", tags=["Users"], summary="What a member did, from the audit log")
async def get_member_activity(user_id: str, caller: dict = Depends(_active_admin), db: AsyncSession = Depends(get_db_dependency)):
    user = await _member(db, user_id, caller["tenant_id"])
    rows = await db.execute(
        select(AuditEntry)
        .where(AuditEntry.tenant_id == user.tenant_id, AuditEntry.actor_id == user.id)
        .order_by(AuditEntry.created_at.desc())
        .limit(50)
    )
    return {
        "user_id": user.id,
        "activity": [{"action": row.action, "resource": row.resource_type, "timestamp": row.created_at} for row in rows.scalars()],
    }
