"""Public contact and pilot requests, stored in the database."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.auth.dependencies import require_role
from shared.core.database import get_db_dependency
from shared.core.models.contact_request import ContactRequest
from shared.middleware.rate_limit import RateLimiter

router = APIRouter()

# Anyone can post here, so the limit is per network address.
_limiter = RateLimiter("contact", per_minute=3, per_day=20)


async def limit_by_address(request: Request) -> None:
    address = request.client.host if request.client else "unknown"
    if not (await _limiter.check(address)).allowed:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many messages. Try again later.")


class ContactCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    organization: str | None = Field(default=None, max_length=160)
    intent: Literal["pilot", "product", "privacy", "security", "other"]
    message: str = Field(min_length=10, max_length=4000)


class ContactRead(ContactCreate):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(limit_by_address)], summary="Leave a message")
async def create_contact_request(data: ContactCreate, db: AsyncSession = Depends(get_db_dependency)) -> dict[str, str]:
    row = ContactRequest(**data.model_dump())
    db.add(row)
    await db.commit()
    return {"id": row.id}


@router.get("", response_model=list[ContactRead], dependencies=[Depends(require_role("super_admin"))], summary="Read messages")
async def list_contact_requests(
    limit: int = Query(50, ge=1, le=200), db: AsyncSession = Depends(get_db_dependency)
) -> list[ContactRequest]:
    rows = await db.execute(select(ContactRequest).order_by(ContactRequest.created_at.desc()).limit(limit))
    return list(rows.scalars())


@router.delete(
    "/{request_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role("super_admin"))],
    summary="Erase a message",
)
async def delete_contact_request(request_id: str, db: AsyncSession = Depends(get_db_dependency)) -> Response:
    row = await db.get(ContactRequest, request_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Message not found")
    await db.delete(row)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
