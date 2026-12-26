"""A written transcript of an interview, only with the candidate's own yes.

The candidate answers through a one-time code, without an account, and can withdraw
the same way: that erases the text and every quote taken from it. AIROS records no
sound and turns no speech into text. A person adds the text and picks each quote. No
model reads it and nothing here is scored.
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.review_service.main import EvidenceRead, criteria_of
from shared.audit import audit
from shared.auth.dependencies import require_member, require_tenant_id
from shared.brain.tasks import now
from shared.core.database import get_db_dependency
from shared.core.models.application import Application
from shared.core.models.candidate import Candidate
from shared.core.models.identity import User
from shared.core.models.interview import Interview, InterviewStatus
from shared.core.models.interview_transcript import InterviewTranscript, erase_text
from shared.core.models.notification import Notification
from shared.core.models.recruitment import Job
from shared.core.models.review import ApplicationEvidence
from shared.core.models.tenant import Tenant
from shared.middleware.rate_limit import RateLimiter
from shared.resume_intelligence.evidence import fold

router = APIRouter()

Db = Annotated[AsyncSession, Depends(get_db_dependency)]
MyTenant = Annotated[str, Depends(require_tenant_id)]
Member = Annotated[dict, Depends(require_member)]
State = Literal["not_asked", "asked", "expired", "refused", "agreed", "withdrawn"]

MAX_TEXT = 200_000  # about three hours of talk
DAYS_TO_ANSWER = 30

# Anyone can post a code here, so the limit is per network address.
_limiter = RateLimiter("interview_transcript", per_minute=20, per_day=500)


async def limit_by_address(request: Request) -> None:
    address = request.client.host if request.client else "unknown"
    if not (await _limiter.check(address)).allowed:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many tries. Wait a minute and try again.")


class Strict(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Ask(Strict):
    interview_id: str


class TextIn(Strict):
    text: str = Field(min_length=20, max_length=MAX_TEXT)


class QuoteIn(Strict):
    criterion: str = Field(min_length=1, max_length=200)
    supports: bool = True
    quote: str = Field(min_length=10, max_length=600, description="Copied from the transcript")
    excerpt: str = Field(min_length=10, max_length=2000, description="What it shows, in the reader's own words")


class Code(Strict):
    # In the body, so the code does not reach access logs.
    code: str = Field(min_length=1, max_length=200)


class AnswerIn(Code):
    agree: bool


class TranscriptRead(BaseModel):
    """What the workspace sees."""

    id: str | None = None
    state: State
    expires_at: datetime | None = None
    answered_at: datetime | None = None
    withdrawn_at: datetime | None = None
    text: str | None = None
    text_added_by_name: str | None = None
    text_added_at: datetime | None = None
    application_id: str | None = None
    criteria: list[str] = []
    evidence: list[EvidenceRead] = []


class Asked(TranscriptRead):
    code: str = Field(description="Shown once. AIROS keeps only a hash of it.")


class OpenTranscript(BaseModel):
    """What the candidate sees."""

    candidate_name: str
    workspace_name: str | None
    job_title: str
    scheduled_at: datetime | None
    state: State
    expires_at: datetime
    answered_at: datetime | None
    withdrawn_at: datetime | None
    text: str | None


def _hash(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


async def _interview(db: AsyncSession, tenant_id: str, interview_id: str, *, lock: bool = False) -> Interview:
    stmt = select(Interview).where(Interview.id == interview_id, Interview.tenant_id == tenant_id)
    interview = (await db.execute(stmt.with_for_update() if lock else stmt)).scalar_one_or_none()
    if interview is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Interview not found")
    return interview


async def _application(db: AsyncSession, interview: Interview) -> tuple[str, list[str]] | None:
    """The application that the interview is about, and the criteria of its job."""
    stmt = (
        select(Application.id, Job)
        .join(Job, Job.id == Application.job_id)
        .where(
            Application.tenant_id == interview.tenant_id, Job.tenant_id == interview.tenant_id,
            Application.candidate_id == interview.candidate_id, Application.job_id == interview.job_id,
        )
    )
    row = (await db.execute(stmt)).first()
    return (row[0], criteria_of(row[1])) if row else None


async def _read(db: AsyncSession, interview: Interview, transcript: InterviewTranscript | None) -> TranscriptRead:
    application = await _application(db, interview)
    shown: dict[str, Any] = {"application_id": application[0], "criteria": application[1]} if application else {}
    if transcript is None:
        return TranscriptRead(state="not_asked", **shown)
    rows = await db.execute(
        select(ApplicationEvidence).where(ApplicationEvidence.transcript_id == transcript.id).order_by(ApplicationEvidence.created_at)
    )
    fields = {"id", "expires_at", "answered_at", "withdrawn_at", "text", "text_added_by_name", "text_added_at"}
    return TranscriptRead(
        state=transcript.state,
        evidence=[EvidenceRead.model_validate(row) for row in rows.scalars()],
        **transcript.model_dump(include=fields),
        **shown,
    )


async def _locked(db: AsyncSession, tenant_id: str, transcript_id: str) -> tuple[InterviewTranscript, Interview]:
    """Locked, so that a quote cannot be saved while the candidate withdraws."""
    stmt = select(InterviewTranscript).where(InterviewTranscript.id == transcript_id, InterviewTranscript.tenant_id == tenant_id)
    transcript = (await db.execute(stmt.with_for_update())).scalar_one_or_none()
    if transcript is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Transcript not found")
    return transcript, await _interview(db, tenant_id, transcript.interview_id)


async def _name(db: AsyncSession, user: dict) -> str:
    name = (await db.execute(select(User.full_name).where(User.id == user["id"]))).scalar_one_or_none()
    return name or user.get("email") or user["id"]


async def _log(db: AsyncSession, transcript: InterviewTranscript, action: str, user: dict | None = None) -> None:
    """Without a user, the candidate did it with their code."""
    await audit(
        db, tenant_id=transcript.tenant_id, action=f"interview_transcript.{action}", resource_type="interview",
        resource_id=transcript.interview_id, actor_id=user["id"] if user else None, actor_email=user.get("email") if user else None,
        details={"transcript_id": transcript.id, "terms_version": transcript.terms_version, "by": "workspace" if user else "candidate"},
    )


@router.get("", response_model=TranscriptRead, summary="The transcript of an interview, and whether the candidate agreed")
async def of_interview(interview_id: str, db: Db, tenant_id: MyTenant, _user: Member) -> TranscriptRead:
    interview = await _interview(db, tenant_id, interview_id)
    found = await db.execute(select(InterviewTranscript).where(InterviewTranscript.interview_id == interview.id))
    return await _read(db, interview, found.scalar_one_or_none())


@router.post("", response_model=Asked, status_code=status.HTTP_201_CREATED, summary="Ask the candidate")
async def ask(data: Ask, db: Db, tenant_id: MyTenant, user: Member) -> Asked:
    """Asked again, it gives a new code and the old one stops working. A yes is never overwritten."""
    # The interview row is the mutex: two clicks cannot ask twice.
    interview = await _interview(db, tenant_id, data.interview_id, lock=True)
    if interview.status == InterviewStatus.CANCELLED:
        raise HTTPException(status.HTTP_409_CONFLICT, "This interview is cancelled")
    found = await db.execute(
        select(InterviewTranscript).where(InterviewTranscript.interview_id == interview.id).with_for_update()
    )
    transcript = found.scalar_one_or_none()
    if transcript and transcript.state == "agreed":
        raise HTTPException(status.HTTP_409_CONFLICT, "The candidate already agreed. A new link would close the one they use to withdraw.")
    code = secrets.token_urlsafe(32)
    if transcript is None:
        transcript = InterviewTranscript(
            tenant_id=tenant_id, interview_id=interview.id, created_by=user["id"], code_hash=_hash(code), expires_at=now()
        )
        db.add(transcript)
    transcript.code_hash, transcript.created_by = _hash(code), user["id"]
    transcript.expires_at = now() + timedelta(days=DAYS_TO_ANSWER)
    transcript.agreed = transcript.answered_at = transcript.withdrawn_at = None
    await db.flush()
    await _log(db, transcript, "asked", user)
    await db.commit()
    return Asked(**(await _read(db, interview, transcript)).model_dump(), code=code)


@router.put("/{transcript_id}/text", response_model=TranscriptRead, summary="Add the text")
async def put_text(transcript_id: str, data: TextIn, db: Db, tenant_id: MyTenant, user: Member) -> TranscriptRead:
    transcript, interview = await _locked(db, tenant_id, transcript_id)
    if transcript.state != "agreed":
        raise HTTPException(status.HTTP_409_CONFLICT, "The candidate has not agreed to a transcript")
    if transcript.text is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "There is already a text. Delete it first: its quotes go with it.")
    transcript.text = data.text.replace("\x00", "")
    transcript.text_added_by_name, transcript.text_added_at = await _name(db, user), now()
    await _log(db, transcript, "text_added", user)
    await db.commit()
    return await _read(db, interview, transcript)


@router.delete("/{transcript_id}/text", response_model=TranscriptRead, summary="Delete the text and its quotes")
async def delete_text(transcript_id: str, db: Db, tenant_id: MyTenant, user: Member) -> TranscriptRead:
    transcript, interview = await _locked(db, tenant_id, transcript_id)
    if transcript.text is not None:
        await erase_text(db, transcript)
        await _log(db, transcript, "text_deleted", user)
        await db.commit()
    return await _read(db, interview, transcript)


@router.post("/{transcript_id}/evidence", response_model=EvidenceRead, status_code=status.HTTP_201_CREATED, summary="Note what a quote shows")
async def add_quote(transcript_id: str, data: QuoteIn, db: Db, tenant_id: MyTenant, user: Member) -> ApplicationEvidence:
    transcript, interview = await _locked(db, tenant_id, transcript_id)
    if transcript.state != "agreed" or transcript.text is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "There is no transcript to quote")
    application = await _application(db, interview)
    if application is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "The candidate has no application for this job, so there is nothing to review")
    application_id, criteria = application
    if data.criterion not in criteria:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "This is not a criterion of the job")
    if fold(data.quote) not in fold(transcript.text):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "These words are not in the transcript. Copy them from it.")
    row = ApplicationEvidence(
        tenant_id=tenant_id, application_id=application_id, source="interview", transcript_id=transcript.id,
        author_id=user["id"], author_name=await _name(db, user), **data.model_dump(),
    )
    db.add(row)
    await db.commit()
    return row


async def _opened(db: AsyncSession, code: str, *, lock: bool = False) -> tuple[InterviewTranscript, Interview]:
    stmt = (
        select(InterviewTranscript, Interview)
        .join(Interview, Interview.id == InterviewTranscript.interview_id)
        .where(InterviewTranscript.code_hash == _hash(code))
    )
    row = (await db.execute(stmt.with_for_update(of=InterviewTranscript) if lock else stmt)).first()
    if row is None or (row[0].state != "agreed" and row[0].expires_at <= now()):  # one answer for wrong and expired
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This link does not open anything. It may have expired. Ask the employer for a new one.")
    return row._tuple()


async def _shown(db: AsyncSession, transcript: InterviewTranscript, interview: Interview) -> OpenTranscript:
    names = [
        (await db.execute(select(column).where(id_ == value))).scalar_one_or_none()
        for column, id_, value in (
            (Candidate.full_name, Candidate.id, interview.candidate_id),
            (Tenant.name, Tenant.id, interview.tenant_id),
            (Job.title, Job.id, interview.job_id),
        )
    ]
    return OpenTranscript(
        candidate_name=names[0] or "",
        workspace_name=names[1],
        job_title=names[2] or "",
        scheduled_at=interview.scheduled_at,
        state=transcript.state,
        **transcript.model_dump(include={"expires_at", "answered_at", "withdrawn_at", "text"}),
    )


@router.post("/open", response_model=OpenTranscript, dependencies=[Depends(limit_by_address)], summary="Read what you are asked")
async def open_question(data: Code, db: Db) -> OpenTranscript:
    return await _shown(db, *await _opened(db, data.code))


@router.post("/answer", response_model=OpenTranscript, dependencies=[Depends(limit_by_address)], summary="Agree, refuse, or withdraw")
async def answer(data: AnswerIn, db: Db) -> OpenTranscript:
    transcript, interview = await _opened(db, data.code, lock=True)
    before = transcript.state
    if before == "withdrawn" and data.agree:
        raise HTTPException(status.HTTP_409_CONFLICT, "You withdrew. If you change your mind, ask the employer for a new link.")
    if before == "withdrawn" or transcript.agreed == data.agree:
        return await _shown(db, transcript, interview)
    if before == "agreed":
        await erase_text(db, transcript)
        transcript.withdrawn_at = now()
        # They can still read here that it is gone.
        transcript.expires_at = max(transcript.expires_at, now() + timedelta(days=DAYS_TO_ANSWER))
        action, said = "withdrawn", "withdrew. The transcript and its quotes are deleted"
    else:
        transcript.agreed, transcript.answered_at = data.agree, now()
        action, said = ("agreed", "agreed to a transcript") if data.agree else ("refused", "does not want a transcript")
    await _log(db, transcript, action)
    # No name in it: a notification stays when the candidate is erased.
    db.add(
        Notification(
            tenant_id=transcript.tenant_id, user_id=transcript.created_by, type="info", title="An answer about a transcript",
            message=f"The candidate {said}.", link=f"/dashboard/interviews/{interview.id}",
        )
    )
    await db.commit()
    return await _shown(db, transcript, interview)
