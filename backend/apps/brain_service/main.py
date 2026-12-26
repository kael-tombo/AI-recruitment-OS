"""Brain Gateway HTTP surface: signed webhooks in, availability out."""
from __future__ import annotations

import logging
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from shared.auth.dependencies import require_authenticated_user
from shared.brain import BrainClient, BrainConfig, verify_signature
from shared.brain.config import get_brain_config
from shared.brain.contracts import WebhookEvent
from shared.core.database import get_db_dependency
from shared.brain.kinds import KINDS
from shared.brain.tasks import advance
from shared.core.models.resume_intelligence import BrainWebhookReceipt

logger = logging.getLogger("airos.brain")
router = APIRouter()
MAX_WEBHOOK_BYTES = 256 * 1024


class BrainStatus(BaseModel):
    available: bool
    reason: str | None = None


async def optional_brain_client(config: BrainConfig = Depends(get_brain_config)) -> AsyncIterator[BrainClient | None]:
    """A client, or None when the integration is off."""
    if config.unavailable_reason():
        yield None
        return
    async with BrainClient(config) as client:
        yield client


async def require_brain_client(
    client: BrainClient | None = Depends(optional_brain_client),
    config: BrainConfig = Depends(get_brain_config),
) -> BrainClient:
    if client is None:
        raise HTTPException(
            status_code=503, detail={"code": "ai_unavailable", "message": config.unavailable_reason()}
        )
    return client


@router.get("/status", response_model=BrainStatus, summary="Whether AI execution is configured")
async def status(
    config: BrainConfig = Depends(get_brain_config),
    _user: dict = Depends(require_authenticated_user),
) -> BrainStatus:
    reason = config.unavailable_reason()
    return BrainStatus(available=reason is None, reason=reason)


@router.post("/webhook", summary="Signed run events from CENTRAL-BRAIN")
async def webhook(
    request: Request,
    config: BrainConfig = Depends(get_brain_config),
    client: BrainClient | None = Depends(optional_brain_client),
    db: AsyncSession = Depends(get_db_dependency),
) -> dict[str, str]:
    raw = b""
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > MAX_WEBHOOK_BYTES:
            raise HTTPException(status_code=413, detail="Webhook body too large")
    # The exact bytes are verified before anything is parsed.
    if not verify_signature(secret=config.signing_secret, raw_body=raw, headers=request.headers):
        raise HTTPException(status_code=401, detail="Invalid signature")
    if client is None:
        raise HTTPException(status_code=503, detail="AI execution is not available")
    try:
        event = WebhookEvent.model_validate_json(raw)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail="Unknown webhook format") from exc

    if await db.get(BrainWebhookReceipt, event.id):
        return {"status": "duplicate"}
    for kind in KINDS:
        found = await db.execute(select(kind.model.id).where(kind.model.brain_run_id == event.run_id))
        task_id = found.scalar_one_or_none()
        if task_id is not None:
            break
    else:
        return {"status": "ignored"}  # deleted here, or not committed yet; the reconciler covers the latter
    # The event is only a hint. The run is read again from the platform.
    await advance(db, client, kind, task_id)
    db.add(BrainWebhookReceipt(event_id=event.id, run_id=event.run_id, event_type=event.type))
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        return {"status": "duplicate"}
    return {"status": "processed"}
