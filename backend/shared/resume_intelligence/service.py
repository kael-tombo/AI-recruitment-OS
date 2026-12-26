"""Business state for resume extraction. The run itself is driven by ``shared.brain.tasks``."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.brain import tasks
from shared.brain.client import BrainClient
from shared.brain.errors import BrainError
from shared.core.models.claim_share import ClaimShareItem
from shared.core.models.resume_intelligence import (
    ACTIVE_EXTRACTION,
    BrainErasureObligation,
    ResumeClaim,
    ResumeDocument,
    ResumeExtraction,
    TextStatus,
)
from shared.resume_intelligence.evidence import ExtractorOutput, check_claims, redact_contacts
from shared.resume_intelligence.workflow import EXTRACTOR_AGENT, RESUME_WORKFLOW, STEP_ID
from shared.skills.standard_names import find_standard_name

logger = logging.getLogger("airos.resume_intelligence")

RECHECK_AFTER = tasks.RECHECK_AFTER


class ExtractionNotAllowed(ValueError):
    """The request cannot lead to an extraction, whatever the platform's state."""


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
        consented_at=tasks.now(),
        workflow_id=RESUME_WORKFLOW.id,
        workflow_version=RESUME_WORKFLOW.version,
    )
    session.add(extraction)
    await session.commit()
    return extraction, True


async def _read_input(session: AsyncSession, extraction: ResumeExtraction) -> dict[str, Any] | None:
    document = await session.get(ResumeDocument, extraction.document_id)
    # No name, user id or file name. Contact details are removed first.
    return {"resume_text": redact_contacts(document.text)} if document else None


async def _store_output(session: AsyncSession, extraction: ResumeExtraction, output: Any) -> bool:
    document = await session.get(ResumeDocument, extraction.document_id)
    if document is None:
        return False
    parsed = ExtractorOutput.model_validate(output)
    for position, checked in enumerate(check_claims(parsed, redact_contacts(document.text))):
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
                skill_match=await asyncio.to_thread(find_standard_name, checked.claim.label) if checked.claim.kind == "skill" else None,
                quote=checked.claim.quote,
                evidence_status=checked.evidence_status.value,
            )
        )
    return True


KIND = tasks.TaskKind(
    name="resume-extraction",
    model=ResumeExtraction,
    agent=EXTRACTOR_AGENT,
    workflow=RESUME_WORKFLOW,
    step_id=STEP_ID,
    gone="The document was deleted.",
    read_input=_read_input,
    store_output=_store_output,
)


async def advance(session: AsyncSession, client: BrainClient, extraction_id: str) -> ResumeExtraction | None:
    return await tasks.advance(session, client, KIND, extraction_id)


def due_for_check(extraction: ResumeExtraction) -> bool:
    return tasks.due_for_check(extraction, RECHECK_AFTER)


async def cancel(session: AsyncSession, client: BrainClient | None, extraction_id: str) -> ResumeExtraction | None:
    return await tasks.cancel(session, client, KIND, extraction_id, by="the document owner")


async def reconcile(session_factory: tasks.SessionFactory, client: BrainClient) -> int:
    return await tasks.reconcile(session_factory, client, KIND, after=RECHECK_AFTER)


async def erase_document(session: AsyncSession, client: BrainClient | None, document_id: str, tenant_id: str) -> int:
    """Erase the document and everything derived from it. Does not commit.

    Returns how many copies remain in CENTRAL-BRAIN. Erasure here never waits
    for the platform: the remaining copies are recorded as obligations.
    """
    stmt = select(ResumeExtraction).where(ResumeExtraction.document_id == document_id).with_for_update()
    remaining = 0
    for extraction in (await session.execute(stmt)).scalars():
        if not extraction.brain_run_id and extraction.last_checked_at is None:
            continue  # never sent anywhere
        if client is not None and extraction.brain_run_id and extraction.status in ACTIVE_EXTRACTION:
            try:
                await client.cancel_run(extraction.brain_run_id, actor=tasks.ACTOR, reason="The document was deleted")
            except BrainError as exc:
                logger.warning("resume.cancel_on_delete_failed run=%s err=%s", extraction.brain_run_id, exc)
        # A submission with an unknown outcome is traceable by its idempotency key.
        reference = extraction.brain_run_id or KIND.idempotency_key(extraction)
        session.add(BrainErasureObligation(tenant_id=tenant_id, brain_run_id=reference))
        remaining += 1
    await session.flush()
    claims = select(ResumeClaim.id).where(ResumeClaim.document_id == document_id)
    await session.execute(delete(ClaimShareItem).where(ClaimShareItem.claim_id.in_(claims)))
    for model in (ResumeClaim, ResumeExtraction):
        await session.execute(delete(model).where(model.document_id == document_id))
    await session.execute(delete(ResumeDocument).where(ResumeDocument.id == document_id))
    return remaining


async def delete_document(session: AsyncSession, client: BrainClient | None, document: ResumeDocument) -> int:
    remaining = await erase_document(session, client, document.id, document.tenant_id)
    await session.commit()
    return remaining
