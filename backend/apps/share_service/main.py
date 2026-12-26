"""A person shows chosen claims to an employer, for a limited time, and sees who looked.

The code is a secret that only the owner can hand over. It opens the claims for a
signed-in member of an employer workspace, never for an anonymous visitor.
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.auth.dependencies import require_authenticated_user, require_member, require_tenant_id
from shared.brain.tasks import now
from shared.core.database import get_db_dependency
from shared.core.models.claim_share import ClaimShare, ClaimShareItem, ClaimShareView
from shared.core.models.identity import User
from shared.core.models.resume_intelligence import EvidenceStatus, ResumeClaim, ResumeDocument, ReviewStatus
from shared.core.models.tenant import Tenant

router = APIRouter()
MAX_OPEN_SHARES = 50
#: Only what the owner confirmed. An unchecked AI claim never leaves their account.
SHAREABLE = (ReviewStatus.ACCEPTED.value, ReviewStatus.CORRECTED.value)

Db = Annotated[AsyncSession, Depends(get_db_dependency)]
Me = Annotated[dict, Depends(require_authenticated_user)]
MyTenant = Annotated[str, Depends(require_tenant_id)]

Evidence = Literal["resume_states_it", "resume_suggests_it", "own_statement"]


class ShareableClaim(BaseModel):
    id: str
    document_name: str
    kind: str
    label: str
    organization: str | None
    period: str | None
    evidence: Evidence


class ShareCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    recipient: str = Field(min_length=1, max_length=200)
    claim_ids: list[str] = Field(min_length=1, max_length=200)
    days: int = Field(default=30, ge=1, le=90)
    show_quotes: bool = False


class ViewRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    viewer_name: str
    workspace_name: str | None
    viewed_at: datetime


class ShareRead(BaseModel):
    id: str
    recipient: str
    show_quotes: bool
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
    active: bool
    claims: int
    views: list[ViewRead]


class ShareCreated(ShareRead):
    code: str = Field(description="Shown once. AIROS keeps only a hash of it.")


class ShareOpen(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # In the body, so the code does not reach access logs.
    code: str = Field(min_length=1, max_length=200)


class SharedClaim(BaseModel):
    kind: str
    label: str
    organization: str | None
    period: str | None
    evidence: Evidence
    quote: str | None


class SharedClaims(BaseModel):
    owner_name: str
    recipient: str
    expires_at: datetime
    claims: list[SharedClaim]


def _evidence(claim: ResumeClaim) -> Evidence:
    """What stands behind the claim. A resume is a statement too: nothing here was verified."""
    if claim.review_status == ReviewStatus.CORRECTED.value:
        return "own_statement"  # the quote supported the old wording
    return {
        EvidenceStatus.QUOTED.value: "resume_states_it",
        EvidenceStatus.INFERRED.value: "resume_suggests_it",
    }.get(claim.evidence_status, "own_statement")


def _hash(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


def _mine(user: dict, tenant_id: str):
    return (ClaimShare.tenant_id == tenant_id, ClaimShare.owner_user_id == user["id"])


def _my_claims(user: dict, tenant_id: str):
    return (
        ResumeClaim.tenant_id == tenant_id,
        ResumeClaim.owner_user_id == user["id"],
        ResumeClaim.review_status.in_(SHAREABLE),
    )


def _read(share: ClaimShare, claims: int, views: list[ClaimShareView]) -> dict:
    return {
        **share.model_dump(include={"id", "recipient", "show_quotes", "created_at", "expires_at", "revoked_at"}),
        "active": share.revoked_at is None and share.expires_at > now(),
        "claims": claims,
        "views": [ViewRead.model_validate(v) for v in views],
    }


@router.get("/claims", response_model=list[ShareableClaim], summary="Claims I confirmed and can share")
async def shareable_claims(db: Db, user: Me, tenant_id: MyTenant) -> list[ShareableClaim]:
    rows = await db.execute(
        select(ResumeClaim, ResumeDocument.file_name)
        .join(ResumeDocument, ResumeDocument.id == ResumeClaim.document_id)
        .where(*_my_claims(user, tenant_id))
        .order_by(ResumeDocument.created_at.desc(), ResumeClaim.position)
    )
    return [
        ShareableClaim(
            id=c.id, document_name=name, kind=c.kind, label=c.corrected_label or c.label,
            organization=c.organization, period=c.period, evidence=_evidence(c),
        )
        for c, name in rows.all()
    ]


@router.get("", response_model=list[ShareRead], summary="What I share, and who opened it")
async def my_shares(db: Db, user: Me, tenant_id: MyTenant) -> list[ShareRead]:
    stmt = select(ClaimShare).where(*_mine(user, tenant_id)).order_by(ClaimShare.created_at.desc())
    shares = list((await db.execute(stmt)).scalars())
    ids = [s.id for s in shares]
    counted = await db.execute(
        select(ClaimShareItem.share_id, func.count())
        .join(ResumeClaim, ResumeClaim.id == ClaimShareItem.claim_id)
        .where(ClaimShareItem.share_id.in_(ids), ResumeClaim.review_status.in_(SHAREABLE))
        .group_by(ClaimShareItem.share_id)
    )
    counts = dict(counted.tuples().all())
    views: dict[str, list[ClaimShareView]] = {}
    seen = await db.execute(
        select(ClaimShareView).where(ClaimShareView.share_id.in_(ids)).order_by(ClaimShareView.viewed_at.desc())
    )
    for view in seen.scalars():
        views.setdefault(view.share_id, []).append(view)
    return [ShareRead(**_read(s, counts.get(s.id, 0), views.get(s.id, []))) for s in shares]


@router.post("", response_model=ShareCreated, status_code=status.HTTP_201_CREATED, summary="Share chosen claims")
async def create_share(data: ShareCreate, db: Db, user: Me, tenant_id: MyTenant) -> ShareCreated:
    wanted = set(data.claim_ids)
    found = await db.execute(select(ResumeClaim.id).where(ResumeClaim.id.in_(wanted), *_my_claims(user, tenant_id)))
    if set(found.scalars()) != wanted:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "You can share only claims that you confirmed or corrected")
    still_open = select(func.count()).select_from(ClaimShare).where(
        *_mine(user, tenant_id), ClaimShare.revoked_at.is_(None), ClaimShare.expires_at > now()
    )
    if (await db.execute(still_open)).scalar_one() >= MAX_OPEN_SHARES:
        raise HTTPException(status.HTTP_409_CONFLICT, "Stop sharing with someone before you add another person.")
    code = secrets.token_urlsafe(32)
    share = ClaimShare(
        tenant_id=tenant_id,
        owner_user_id=user["id"],
        recipient=data.recipient,
        code_hash=_hash(code),
        show_quotes=data.show_quotes,
        expires_at=now() + timedelta(days=data.days),
    )
    db.add(share)
    await db.flush()
    db.add_all(ClaimShareItem(share_id=share.id, claim_id=claim_id) for claim_id in wanted)
    await db.commit()
    return ShareCreated(**_read(share, len(wanted), []), code=code)


@router.post("/{share_id}/revoke", response_model=ShareRead, summary="Stop sharing now")
async def revoke(share_id: str, db: Db, user: Me, tenant_id: MyTenant) -> ShareRead:
    share = (await db.execute(select(ClaimShare).where(ClaimShare.id == share_id, *_mine(user, tenant_id)))).scalar_one_or_none()
    if share is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Share not found")
    if share.revoked_at is None:
        share.revoked_at = now()
        await db.commit()
    return next(s for s in await my_shares(db, user, tenant_id) if s.id == share_id)


@router.post("/open", response_model=SharedClaims, summary="Read claims that someone shared with you")
async def open_share(
    data: ShareOpen, db: Db, tenant_id: MyTenant, user: dict = Depends(require_member)
) -> SharedClaims:
    """Each opening is recorded with the reader's name, and the owner sees it."""
    row = (
        await db.execute(
            select(ClaimShare, User.full_name)
            .join(User, User.id == ClaimShare.owner_user_id)
            .where(ClaimShare.code_hash == _hash(data.code), ClaimShare.revoked_at.is_(None), ClaimShare.expires_at > now())
        )
    ).first()
    if row is None:  # one answer for wrong, stopped and expired
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This code does not open anything. It may have expired, or the person stopped sharing.")
    share, owner_name = row
    claims = await db.execute(
        select(ResumeClaim)
        .join(ClaimShareItem, ClaimShareItem.claim_id == ResumeClaim.id)
        .where(ClaimShareItem.share_id == share.id, ResumeClaim.review_status.in_(SHAREABLE))
        .order_by(ResumeClaim.document_id, ResumeClaim.position)
    )
    shown = []
    for claim in claims.scalars():
        evidence = _evidence(claim)
        quote = claim.quote if share.show_quotes and evidence != "own_statement" else None
        shown.append(
            SharedClaim(
                kind=claim.kind, label=claim.corrected_label or claim.label, organization=claim.organization,
                period=claim.period, evidence=evidence, quote=quote,
            )
        )
    name = (await db.execute(select(User.full_name).where(User.id == user["id"]))).scalar_one_or_none()
    workspace = await db.get(Tenant, tenant_id)
    db.add(
        ClaimShareView(
            share_id=share.id,
            viewer_tenant_id=tenant_id,
            viewer_user_id=user["id"],
            viewer_name=name or user.get("email") or user["id"],
            workspace_name=workspace.name if workspace else None,
        )
    )
    await db.commit()
    return SharedClaims(owner_name=owner_name, recipient=share.recipient, expires_at=share.expires_at, claims=shown)
