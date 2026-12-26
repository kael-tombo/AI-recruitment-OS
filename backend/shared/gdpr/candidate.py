"""Everything a workspace holds about one candidate: where it is, and how to erase it.

Every path that removes a candidate goes through :func:`erase_candidate`. The export
(``shared/gdpr/candidate_export.py``) reads the same rows, from :func:`rows_about`.
``tests/test_candidate_erasure.py`` fills every table, erases, then searches the
whole database: a new table that points at a candidate fails it until it is
added here.

Not reached: copies outside this database (a webhook's receiver, a video
provider, an email already sent, a backup) and names typed into free text about
something else, such as a chat with the assistant.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import String, cast, delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.core.models import recruitment
from shared.core.models.application import Application
from shared.core.models.assessment import Answer, Assessment, Question
from shared.core.models.audit_log import AuditLog
from shared.core.models.candidate import Candidate, CandidateProfile, CandidateSkill, ExperienceEntry
from shared.core.models.candidate_activity import CandidateActivity
from shared.core.models.coding_assessment import CodingSubmission
from shared.core.models.compliance import AuditEntry, ConsentRecord, DataExportRequest
from shared.core.models.email_sequence import EmailSequenceEnrollment
from shared.core.models.evaluation import Evaluation
from shared.core.models.interview import Interview, InterviewFeedback, InterviewQuestion, InterviewSession
from shared.core.models.interview_transcript import InterviewTranscript
from shared.core.models.message import Conversation, Message
from shared.core.models.offer import Offer, OfferSignature
from shared.core.models.pair_programming import CodeSnapshot, CodingSession, ExecutionResult, PPEEvaluation
from shared.core.models.referral import Referral
from shared.core.models.review import erase_applications
from shared.core.models.screening import ScreeningResult
from shared.core.models.tag import TagApplication
from shared.core.models.talent_pool import TalentPoolMember
from shared.core.models.video import VideoInterview, VideoRecording
from shared.core.models.video_interview import VideoParticipant, VideoRoom
from shared.core.models.webhook import WebhookDelivery
from shared.files import storage

#: Rows found by their own ``candidate_id``, removed after the rows that hang from them.
_OF_THE_CANDIDATE: tuple[Any, ...] = (
    Interview, VideoInterview, Offer, Assessment, Conversation, CodingSession,
    Evaluation, CodingSubmission, PPEEvaluation, Referral, ConsentRecord, DataExportRequest,
    recruitment.Application, CandidateProfile, CandidateSkill, ExperienceEntry, CandidateActivity,
    TalentPoolMember, ScreeningResult,
)


def rows_about(candidate_id: str, tenant_id: str) -> tuple[tuple[Any, Any], ...]:
    """Every (model, condition) that leads to the candidate, rows before the rows they hang from.

    Applications, with their evidence, decisions and letters, are not in the list:
    ``shared/core/models/review.py`` owns them.
    """

    def mine(model: Any) -> Any:
        return select(model.id).where(model.candidate_id == candidate_id, model.tenant_id == tenant_id)

    interviews, sessions = mine(Interview), mine(CodingSession)
    rooms = select(VideoRoom.id).where(VideoRoom.interview_id.in_(interviews), VideoRoom.tenant_id == tenant_id)
    interview_sessions = select(InterviewSession.id).where(InterviewSession.interview_id.in_(interviews))
    # The body of an event holds the name and the email address.
    names_them = cast(WebhookDelivery.payload, String).contains(f'"{candidate_id}"', autoescape=True)
    return (
        (InterviewQuestion, InterviewQuestion.session_id.in_(interview_sessions)),
        (InterviewSession, InterviewSession.interview_id.in_(interviews)),
        (InterviewFeedback, InterviewFeedback.interview_id.in_(interviews)),
        (InterviewTranscript, InterviewTranscript.interview_id.in_(interviews)),
        (VideoParticipant, VideoParticipant.room_id.in_(rooms)),
        (VideoRoom, VideoRoom.id.in_(rooms)),
        (VideoRecording, VideoRecording.video_interview_id.in_(mine(VideoInterview))),
        (OfferSignature, OfferSignature.offer_id.in_(mine(Offer))),
        (Answer, Answer.assessment_id.in_(mine(Assessment))),
        (Question, Question.assessment_id.in_(mine(Assessment))),
        (Message, Message.conversation_id.in_(mine(Conversation))),
        (ExecutionResult, ExecutionResult.session_id.in_(sessions)),
        (CodeSnapshot, CodeSnapshot.session_id.in_(sessions)),
        (EmailSequenceEnrollment, EmailSequenceEnrollment.candidate_id == candidate_id),
        (TagApplication, (TagApplication.entity_type == "candidate") & (TagApplication.entity_id == candidate_id)),
        (WebhookDelivery, (WebhookDelivery.tenant_id == tenant_id) & names_them),
        *((model, (model.candidate_id == candidate_id) & (model.tenant_id == tenant_id)) for model in _OF_THE_CANDIDATE),
    )


async def erase_candidate(db: AsyncSession, candidate: Candidate) -> None:
    """Erase the candidate, everything written about them, and their file. Does not commit.

    The audit trail keeps that something happened and who did it, without the details.
    """
    id_, tenant_id = candidate.id, candidate.tenant_id
    await erase_applications(db, tenant_id, Application.candidate_id == id_)
    for model, condition in rows_about(id_, tenant_id):
        await db.execute(delete(model).where(condition).execution_options(synchronize_session=False))

    for model, nothing in ((AuditEntry, "{}"), (AuditLog, {})):
        about = (model.tenant_id == tenant_id, or_(model.resource_id == id_, cast(model.details, String).contains(f'"{id_}"', autoescape=True)))
        await db.execute(update(model).where(*about).values(details=nothing).execution_options(synchronize_session=False))

    file_id = candidate.resume_file_id
    await db.delete(candidate)
    await db.flush()
    if file_id:
        # A merge can hand the file to the record that is kept.
        others = await db.scalar(select(func.count()).select_from(Candidate).where(Candidate.resume_file_id == file_id))
        if not others:
            storage.delete_file(file_id)
