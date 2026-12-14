"""Business state for resume extraction.

Order matters. The intent is committed before CENTRAL-BRAIN is called, with the
extraction id as the idempotency key. A crash, a timeout or a lost reply then
leaves a ``queued`` row that can be sent again and always maps to one run.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import datetime, timedelta, timezone

from pydantic import ValidationError
from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.brain.client import BrainClient
from shared.brain.contracts import RunView
from shared.brain.errors import BrainConflict, BrainError, BrainHeld, BrainRejected, BrainUnavailable
from shared.core.models.resume_intelligence import (
    ACTIVE_EXTRACTION,
    BrainErasureObligation,
    ExtractionStatus,
    ResumeClaim,
    ResumeDocument,
    ResumeExtraction,
    TextStatus,
)
from shared.resume_intelligence.evidence import ExtractorOutput, check_claims, redact_contacts
from shared.resume_intelligence.workflow import EXTRACTOR_AGENT, RESUME_WORKFLOW, RUN_BUDGET, STEP_ID

logger = logging.getLogger("airos.resume_intelligence")

RECHECK_AFTER = timedelta(seconds=2)
# The platform gets no user identifier, only which system asked.
_ACTOR = "airos"
SessionFactory = Callable[[], AbstractAsyncContextManager[AsyncSession]]


class ExtractionNotAllowed(ValueError):
    """The request cannot lead to an extraction, whatever the platform's state."""


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def _locked(session: AsyncSession, extraction_id: str) -> ResumeExtraction | None:
    """Lock the row so a webhook, a poll and the reconciler take turns."""
    stmt = select(ResumeExtraction).where(ResumeExtraction.id == extraction_id)
    stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return (await session.execute(stmt)).scalar_one_or_none()


async def request_extraction(session: AsyncSession, document: ResumeDocument, user_id: str) -> tuple[ResumeExtraction, bool]:
    """Record the intent. Returns the active extraction when there already is one."""
    if document.text_status != TextStatus.EXTRACTED.value:
        raise ExtractionNotAllowed("This document has no readable text. It looks like a scan; upload a text-based PDF or a DOCX.")
    # The document row is the mutex: two clicks cannot start two runs.
    await session.execute(select(ResumeDocument.id).where(ResumeDocument.id == document.id).with_for_update())
    active = await session.execute(
        select(ResumeExtraction).where(
            ResumeExtraction.document_id == document.id, ResumeExtraction.status.in_(ACTIVE_EXTRACTION)
        )
    )
    existing = active.scalars().first()
    if existing:
        return existing, False
    extraction = ResumeExtraction(
        tenant_id=document.tenant_id,
        document_id=document.id,
        requested_by=user_id,
        consented_at=_now(),
        workflow_id=RESUME_WORKFLOW.id,
        workflow_version=RESUME_WORKFLOW.version,
    )
    session.add(extraction)
    await session.commit()
    return extraction, True


def _idempotency_key(extraction: ResumeExtraction) -> str:
    return f"resume-extraction:{extraction.id}"


def _finish(extraction: ResumeExtraction, status: ExtractionStatus, error: str | None = None) -> None:
    extraction.status = status.value
    extraction.error = error
    extraction.finished_at = _now()


async def _submit(session: AsyncSession, client: BrainClient, extraction: ResumeExtraction) -> None:
    document = await session.get(ResumeDocument, extraction.document_id)
    if document is None:
        _finish(extraction, ExtractionStatus.CANCELLED, "The document was deleted.")
        return
    await client.register_agent(EXTRACTOR_AGENT)
    await client.register_workflow(RESUME_WORKFLOW)
    run = await client.start_run(
        workflow=RESUME_WORKFLOW,
        tenant=extraction.tenant_id,
        # No name, user id or file name. Contact details are removed first.
        input={"resume_text": redact_contacts(document.text), "correlationId": extraction.id},
        idempotency_key=_idempotency_key(extraction),
        budget=RUN_BUDGET,
    )
    extraction.brain_run_id = run.id
    extraction.status = ExtractionStatus.RUNNING.value
    extraction.error = None


async def _apply_run(session: AsyncSession, extraction: ResumeExtraction, run: RunView) -> None:
    if run.tenant != extraction.tenant_id:
        _finish(extraction, ExtractionStatus.FAILED, "The run belongs to another tenant; its result was discarded.")
        logger.error("resume.tenant_mismatch extraction=%s run=%s", extraction.id, run.id)
        return
    if not run.finished:
        return
    extraction.input_tokens = run.usage.input_tokens
    extraction.output_tokens = run.usage.output_tokens
    extraction.cost_usd = run.usage.cost_usd
    if run.status == "cancelled":
        _finish(extraction, ExtractionStatus.CANCELLED, run.error)
        return
    step = run.step(STEP_ID)
    if run.status != "succeeded" or step is None:
        _finish(extraction, ExtractionStatus.FAILED, run.error or (step.error if step else None) or "The run failed.")
        return
    document = await session.get(ResumeDocument, extraction.document_id)
    if document is None:
        _finish(extraction, ExtractionStatus.CANCELLED, "The document was deleted.")
        return
    try:
        output = ExtractorOutput.model_validate(step.output)
    except ValidationError as exc:
        _finish(extraction, ExtractionStatus.FAILED, "The result did not match the expected format and was discarded.")
        logger.warning("resume.invalid_output extraction=%s errors=%d", extraction.id, exc.error_count())
        return
    for position, checked in enumerate(check_claims(output, redact_contacts(document.text))):
        session.add(
            ResumeClaim(
                tenant_id=document.tenant_id,
                owner_user_id=document.owner_user_id,
                document_id=document.id,
                extraction_id=extraction.id,
                position=position,
                kind=checked.claim.kind,
                label=checked.claim.label,
                organization=checked.claim.organization,
                period=checked.claim.period,
                normalized_skill=checked.normalized_skill,
                quote=checked.claim.quote,
                evidence_status=checked.evidence_status.value,
            )
        )
    _finish(extraction, ExtractionStatus.SUCCEEDED)


async def advance(session: AsyncSession, client: BrainClient, extraction_id: str) -> ResumeExtraction | None:
    """Move one extraction forward from the platform's current state, then commit."""
    extraction = await _locked(session, extraction_id)
    if extraction is None or extraction.status not in ACTIVE_EXTRACTION:
        await session.commit()
        return extraction
    if extraction.brain_run_id is None and extraction.last_checked_at is None:
        # Written before the first call, so a deletion after a crash still knows
        # that a run may exist on the platform.
        extraction.last_checked_at = _now()
        await session.commit()
        extraction = await _locked(session, extraction_id)
        if extraction is None or extraction.status not in ACTIVE_EXTRACTION:
            await session.commit()
            return extraction
    extraction.last_checked_at = _now()
    try:
        if extraction.brain_run_id is None:
            await _submit(session, client, extraction)
        else:
            await _apply_run(session, extraction, await client.get_run(extraction.brain_run_id))
    except (BrainUnavailable, BrainHeld) as exc:
        # The outcome is unknown or delayed, so keep the row active and say why.
        extraction.error = str(exc)
    except BrainConflict:
        _finish(extraction, ExtractionStatus.FAILED, "The extraction workflow version conflicts with the one on CENTRAL-BRAIN.")
        logger.error("resume.definition_conflict workflow=%s v%s", RESUME_WORKFLOW.id, RESUME_WORKFLOW.version)
    except BrainRejected as exc:
        _finish(extraction, ExtractionStatus.FAILED, f"CENTRAL-BRAIN refused the request: {exc}")
    await session.commit()
    return extraction


def due_for_check(extraction: ResumeExtraction) -> bool:
    if extraction.status not in ACTIVE_EXTRACTION:
        return False
    return extraction.last_checked_at is None or _now() - extraction.last_checked_at >= RECHECK_AFTER


async def cancel(session: AsyncSession, client: BrainClient | None, extraction_id: str) -> ResumeExtraction | None:
    extraction = await _locked(session, extraction_id)
    if extraction is None or extraction.status not in ACTIVE_EXTRACTION:
        await session.commit()
        return extraction
    if extraction.brain_run_id:
        if client is None:
            raise BrainUnavailable("The run cannot be cancelled while CENTRAL-BRAIN is unavailable.")
        run = await client.cancel_run(extraction.brain_run_id, actor=_ACTOR, reason="Cancelled by the document owner")
        if run.status == "succeeded":  # it finished first; keep the real outcome
            await _apply_run(session, extraction, run)
            await session.commit()
            return extraction
    _finish(extraction, ExtractionStatus.CANCELLED, "Cancelled by the document owner.")
    await session.commit()
    return extraction


async def delete_document(session: AsyncSession, client: BrainClient | None, document: ResumeDocument) -> int:
    """Erase the document and everything derived from it.

    Returns how many copies remain in CENTRAL-BRAIN. Erasure here never waits
    for the platform: the remaining copies are recorded as obligations.
    """
    stmt = select(ResumeExtraction).where(ResumeExtraction.document_id == document.id).with_for_update()
    remaining = 0
    for extraction in (await session.execute(stmt)).scalars():
        if not extraction.brain_run_id and extraction.last_checked_at is None:
            continue  # never sent anywhere
        if client is not None and extraction.brain_run_id and extraction.status in ACTIVE_EXTRACTION:
            try:
                await client.cancel_run(extraction.brain_run_id, actor=_ACTOR, reason="The document was deleted")
            except BrainError as exc:
                logger.warning("resume.cancel_on_delete_failed run=%s err=%s", extraction.brain_run_id, exc)
        # A submission with an unknown outcome is traceable by its idempotency key.
        reference = extraction.brain_run_id or _idempotency_key(extraction)
        session.add(BrainErasureObligation(tenant_id=document.tenant_id, brain_run_id=reference))
        remaining += 1
    await session.flush()
    for model in (ResumeClaim, ResumeExtraction):
        await session.execute(delete(model).where(model.document_id == document.id))
    await session.execute(delete(ResumeDocument).where(ResumeDocument.id == document.id))
    await session.commit()
    return remaining


async def reconcile(session_factory: SessionFactory, client: BrainClient, *, limit: int = 50) -> int:
    """Catch up after missed webhooks, restarts and outages. Safe on many workers."""
    cutoff = _now() - RECHECK_AFTER
    async with session_factory() as session:
        stmt = (
            select(ResumeExtraction.id)
            .where(
                ResumeExtraction.status.in_(ACTIVE_EXTRACTION),
                or_(ResumeExtraction.last_checked_at.is_(None), ResumeExtraction.last_checked_at < cutoff),
            )
            .order_by(ResumeExtraction.created_at)
            .limit(limit)
        )
        ids = list((await session.execute(stmt)).scalars())
    for extraction_id in ids:
        try:
            async with session_factory() as session:
                await advance(session, client, extraction_id)
        except Exception:
            logger.exception("resume.reconcile_failed extraction=%s", extraction_id)
    return len(ids)
