"""Support tickets. The author and the platform operator can read one, nobody else."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.auth import require_tenant_id
from shared.auth.dependencies import require_authenticated_user
from shared.core.database import get_db_dependency
from shared.core.models.support import SupportMessage, SupportTicket


# ── Models ─────────────────────────────────────────────────────────────────────

TicketPriority = Literal["low", "normal", "high", "urgent"]
TicketStatus = Literal["open", "in_progress", "waiting_customer", "closed", "resolved"]
TicketCategory = Literal["bug", "feature_request", "billing", "account", "integration", "general"]


class TicketCreate(BaseModel):
    subject: str = Field(..., min_length=2, max_length=200)
    description: str = Field(..., min_length=1, max_length=5000)
    category: TicketCategory = "general"
    priority: TicketPriority = "normal"
    metadata: Optional[dict[str, Any]] = None


class TicketUpdate(BaseModel):
    subject: Optional[str] = Field(None, min_length=2, max_length=200)
    status: Optional[TicketStatus] = None
    priority: Optional[TicketPriority] = None
    category: Optional[TicketCategory] = None
    assigned_to: Optional[str] = None


class MessageCreate(BaseModel):
    body: str = Field(..., min_length=1, max_length=5000)
    attachments: Optional[list[str]] = None


class TicketMessage(BaseModel):
    id: str
    ticket_id: str
    author: str
    is_staff: bool
    body: str
    attachments: list[str] = []
    created_at: str


class Ticket(BaseModel):
    id: str
    subject: str
    description: str
    status: str
    priority: str
    category: str
    created_by: str
    assigned_to: Optional[str] = None
    created_at: str
    updated_at: str
    closed_at: Optional[str] = None
    message_count: int = 0
    metadata: dict[str, Any] = Field(default_factory=dict)


class TicketDetail(Ticket):
    messages: list[TicketMessage] = []


class TicketListResponse(BaseModel):
    data: list[Ticket]
    total: int


class HealthResponse(BaseModel):
    status: str = "healthy"
    service: str = "support"


# ── Helpers ────────────────────────────────────────────────────────────────────

_CLOSED = ("closed", "resolved")

router = APIRouter()
_User = Depends(require_authenticated_user)
_Db = Depends(get_db_dependency)


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _iso(moment: datetime) -> str:
    return moment.replace(tzinfo=timezone.utc).isoformat()


def _is_operator(user: dict[str, Any]) -> bool:
    return user.get("role") == "super_admin"


def _to_ticket(t: SupportTicket, message_count: int) -> Ticket:
    return Ticket(
        **t.model_dump(include={"id", "subject", "description", "status", "priority", "category", "created_by", "assigned_to"}),
        created_at=_iso(t.created_at),
        updated_at=_iso(t.updated_at),
        closed_at=_iso(t.closed_at) if t.closed_at else None,
        message_count=message_count,
        metadata=t.details,
    )


def _to_message(m: SupportMessage) -> TicketMessage:
    return TicketMessage(**m.model_dump(exclude={"created_at"}), created_at=_iso(m.created_at))


async def _count_messages(db: AsyncSession, ticket_ids: list[str]) -> dict[str, int]:
    rows = await db.execute(
        select(SupportMessage.ticket_id, func.count())
        .where(SupportMessage.ticket_id.in_(ticket_ids))
        .group_by(SupportMessage.ticket_id)
    )
    return dict(rows.tuples().all())


async def _own_ticket(ticket_id: str, user: dict[str, Any], db: AsyncSession) -> SupportTicket:
    """The ticket, for its author or the platform operator. 404 for anyone else."""
    ticket = await db.get(SupportTicket, ticket_id)
    if ticket is None or not (
        _is_operator(user) or (ticket.created_by == user["id"] and ticket.tenant_id == user["tenant_id"])
    ):
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


def _set_status(ticket: SupportTicket, status: str) -> None:
    ticket.status = status
    ticket.closed_at = (ticket.closed_at or _now()) if status in _CLOSED else None


def _message(ticket_id: str, user: dict[str, Any], body: str, attachments: list[str] | None = None) -> SupportMessage:
    staff = _is_operator(user)  # decided by the role, never by the request body
    return SupportMessage(
        ticket_id=ticket_id, author="support_staff" if staff else user["id"], is_staff=staff, body=body, attachments=attachments or []
    )


async def _save(ticket: SupportTicket, db: AsyncSession) -> Ticket:
    ticket.updated_at = _now()
    await db.commit()
    return _to_ticket(ticket, (await _count_messages(db, [ticket.id])).get(ticket.id, 0))


# ── Routes ─────────────────────────────────────────────────────────────────────


@router.get("/health", response_model=HealthResponse, tags=["Support"])
async def health() -> HealthResponse:
    return HealthResponse()


@router.post("/tickets", response_model=Ticket, tags=["Support"])
async def create_ticket(
    data: TicketCreate, user: dict = _User, tenant_id: str = Depends(require_tenant_id), db: AsyncSession = _Db
):
    ticket = SupportTicket(
        tenant_id=tenant_id, created_by=user["id"], details=data.metadata or {}, **data.model_dump(exclude={"metadata"})
    )
    db.add(ticket)
    await db.flush()  # the message refers to the ticket
    db.add(SupportMessage(ticket_id=ticket.id, author=user["id"], body=data.description))
    await db.commit()
    return _to_ticket(ticket, 1)


@router.get("/tickets", response_model=TicketListResponse, tags=["Support"])
async def list_tickets(
    status_filter: Optional[TicketStatus] = Query(None, alias="status"),
    priority: Optional[TicketPriority] = Query(None),
    mine_only: bool = Query(True),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: dict = _User,
    db: AsyncSession = _Db,
):
    wanted = []
    if mine_only or not _is_operator(user):
        wanted += [SupportTicket.created_by == user["id"], SupportTicket.tenant_id == user["tenant_id"]]
    if status_filter:
        wanted.append(SupportTicket.status == status_filter)
    if priority:
        wanted.append(SupportTicket.priority == priority)
    total = (await db.execute(select(func.count()).select_from(SupportTicket).where(*wanted))).scalar_one()
    newest = select(SupportTicket).where(*wanted).order_by(SupportTicket.updated_at.desc(), SupportTicket.id)
    tickets = (await db.execute(newest.offset(offset).limit(limit))).scalars().all()
    counts = await _count_messages(db, [t.id for t in tickets])
    return TicketListResponse(data=[_to_ticket(t, counts.get(t.id, 0)) for t in tickets], total=total)


@router.get("/tickets/{ticket_id}", response_model=TicketDetail, tags=["Support"])
async def get_ticket(ticket_id: str, user: dict = _User, db: AsyncSession = _Db):
    ticket = await _own_ticket(ticket_id, user, db)
    rows = await db.execute(
        select(SupportMessage).where(SupportMessage.ticket_id == ticket_id).order_by(SupportMessage.created_at)
    )
    messages = [_to_message(m) for m in rows.scalars()]
    return TicketDetail(**_to_ticket(ticket, len(messages)).model_dump(), messages=messages)


@router.put("/tickets/{ticket_id}", response_model=Ticket, tags=["Support"])
async def update_ticket(ticket_id: str, data: TicketUpdate, user: dict = _User, db: AsyncSession = _Db):
    ticket = await _own_ticket(ticket_id, user, db)
    if "assigned_to" in data.model_fields_set:
        if not _is_operator(user):
            raise HTTPException(status_code=403, detail="Only support staff can assign a ticket")
        ticket.assigned_to = data.assigned_to
    for field, value in data.model_dump(exclude_none=True, exclude={"assigned_to", "status"}).items():
        setattr(ticket, field, value)
    if data.status:
        _set_status(ticket, data.status)
    return await _save(ticket, db)


@router.post("/tickets/{ticket_id}/messages", response_model=TicketMessage, tags=["Support"])
async def add_message(ticket_id: str, data: MessageCreate, user: dict = _User, db: AsyncSession = _Db):
    ticket = await _own_ticket(ticket_id, user, db)
    message = _message(ticket_id, user, data.body, data.attachments)
    db.add(message)
    if message.is_staff and ticket.status == "open":
        ticket.status = "in_progress"
    await _save(ticket, db)
    return _to_message(message)


@router.post("/tickets/{ticket_id}/close", response_model=Ticket, tags=["Support"])
async def close_ticket(
    ticket_id: str,
    resolution: Optional[str] = Query(None, max_length=5000),
    user: dict = _User,
    db: AsyncSession = _Db,
):
    ticket = await _own_ticket(ticket_id, user, db)
    _set_status(ticket, "closed")
    if resolution:
        db.add(_message(ticket_id, user, f"[Resolution] {resolution}"))
    return await _save(ticket, db)


@router.post("/tickets/{ticket_id}/reopen", response_model=Ticket, tags=["Support"])
async def reopen_ticket(ticket_id: str, user: dict = _User, db: AsyncSession = _Db):
    ticket = await _own_ticket(ticket_id, user, db)
    _set_status(ticket, "open")
    return await _save(ticket, db)


@router.delete("/tickets/{ticket_id}", tags=["Support"])
async def delete_ticket(ticket_id: str, user: dict = _User, db: AsyncSession = _Db):
    ticket = await _own_ticket(ticket_id, user, db)
    await db.execute(delete(SupportMessage).where(SupportMessage.ticket_id == ticket_id))
    await db.delete(ticket)
    await db.commit()
    return {"id": ticket_id, "deleted": True}


@router.get("/stats", tags=["Support"], summary="Count the caller's own tickets")
async def get_stats(user: dict = _User, db: AsyncSession = _Db):
    rows = await db.execute(
        select(SupportTicket.status, func.count())
        .where(SupportTicket.created_by == user["id"], SupportTicket.tenant_id == user["tenant_id"])
        .group_by(SupportTicket.status)
    )
    by_status = dict(rows.tuples().all())
    return {
        "total": sum(by_status.values()),
        "by_status": by_status,
        "open": by_status.get("open", 0) + by_status.get("in_progress", 0),
    }
