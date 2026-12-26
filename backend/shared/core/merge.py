"""Move the hiring record of a duplicate candidate to the one that is kept."""
from __future__ import annotations

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.core.models import recruitment
from shared.core.models.application import PIPELINE_STAGES, Application, ApplicationStage
from shared.core.models.assessment import Assessment
from shared.core.models.candidate import Candidate
from shared.core.models.coding_assessment import CodingSubmission
from shared.core.models.compliance import ConsentRecord, DataDeletionRequest, DataExportRequest
from shared.core.models.evaluation import Evaluation
from shared.core.models.interview import Interview
from shared.core.models.message import Conversation
from shared.core.models.offer import Offer
from shared.core.models.pair_programming import CodingSession, PPEEvaluation
from shared.core.models.referral import Referral
from shared.core.models.review import ApplicationEvidence, HiringDecision, sync_candidate_status
from shared.core.models.video import VideoInterview

#: Rows that only need to point at the other person.
_FOLLOWS_THE_PERSON = (
    Interview, VideoInterview, Offer, Assessment, Evaluation, CodingSubmission, CodingSession, PPEEvaluation,
    Conversation, Referral, ConsentRecord, DataExportRequest, DataDeletionRequest, recruitment.Application,
)


class BothDecided(Exception):
    """Both records hold a decision for the same job. Only a person can say which one stands."""


def _is_decided(application: Application, recorded: set[str]) -> bool:
    return application.id in recorded or ApplicationStage(application.stage) in {
        ApplicationStage.OFFER, ApplicationStage.HIRED, ApplicationStage.REJECTED,
    }


async def merge_hiring_record(db: AsyncSession, primary: Candidate, secondary: Candidate) -> int:
    """Move applications with their evidence and decisions, interviews, offers and consents.

    Call it before any other change: it raises ``BothDecided`` without having
    changed anything. Returns how many applications moved. Does not commit.
    """
    tenant_id = primary.tenant_id
    rows = await db.execute(
        select(Application)
        .where(Application.tenant_id == tenant_id, Application.candidate_id.in_([primary.id, secondary.id]))
        .with_for_update()
    )
    kept, moving = {}, []
    for application in rows.scalars():
        if application.candidate_id == primary.id:
            kept[application.job_id] = application
        else:
            moving.append(application)

    ids = [application.id for application in (*kept.values(), *moving)]
    recorded = set((await db.execute(select(HiringDecision.application_id).where(HiringDecision.application_id.in_(ids)))).scalars())
    pairs = [(kept[a.job_id], a) for a in moving if a.job_id in kept]
    if any(_is_decided(ours, recorded) and _is_decided(theirs, recorded) for ours, theirs in pairs):
        raise BothDecided

    for ours, theirs in pairs:
        # The decided one stays, with its record. Otherwise the one that went further.
        theirs_stays = _is_decided(theirs, recorded) or (
            not _is_decided(ours, recorded)
            and PIPELINE_STAGES.index(ApplicationStage(theirs.stage).value)
            > PIPELINE_STAGES.index(ApplicationStage(ours.stage).value)
        )
        stays, goes = (theirs, ours) if theirs_stays else (ours, theirs)
        stays.applied_at = min(ours.applied_at, theirs.applied_at)
        if goes.notes and goes.notes != stays.notes:
            stays.notes = "\n\n".join(filter(None, [stays.notes, goes.notes]))
        for table in (ApplicationEvidence, Interview):
            await db.execute(update(table).where(table.application_id == goes.id).values(application_id=stays.id))
        await db.delete(goes)
        job = await db.get(recruitment.Job, goes.job_id)
        if job is not None and job.tenant_id == tenant_id and job.applicants_count:
            job.applicants_count -= 1

    for application in moving:
        application.candidate_id = primary.id
    for table in _FOLLOWS_THE_PERSON:
        await db.execute(
            update(table)
            .where(table.tenant_id == tenant_id, table.candidate_id == secondary.id)
            .values(candidate_id=primary.id)
        )
    await db.flush()
    if moving:
        await sync_candidate_status(db, primary)
    return len(moving)
