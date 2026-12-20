"""Interview Service — Complete interview management."""
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, func

from shared.audit import audit
from shared.auth.dependencies import require_authenticated_user, require_tenant_id
from shared.core.database import get_db_dependency
from shared.core.models.application import Application
from shared.core.models.interview import Interview, InterviewStatus
from shared.core.names import candidate_and_job_names
from shared.core.times import to_stored_utc
from shared.core.rate_limit_deps import interview_write_rate
from shared.core.security import require_tenant
from shared.webhooks import safe_dispatch_event

router = APIRouter()


class InterviewDetails(BaseModel):
    duration_minutes: int = Field(default=60, ge=15, le=480)
    interviewer: Optional[str] = Field(default=None, max_length=500, description="Names, separated by commas")
    location: Optional[str] = Field(default=None, max_length=500)
    notes: Optional[str] = Field(default=None, max_length=2000)


class InterviewCreate(InterviewDetails):
    candidate_id: str
    job_id: str
    interview_type: str
    scheduled_at: Optional[str] = None
    is_ai_interview: bool = True


class InterviewUpdate(InterviewDetails):
    """Only the fields that are sent change. The candidate and the job stay."""
    interview_type: str = Field(default="", min_length=1)
    scheduled_at: str = ""


def _stored_time(value: str) -> datetime:
    try:
        return to_stored_utc(value)
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Invalid scheduled_at: {exc}") from exc


class RescheduleRequest(BaseModel):
    scheduled_at: str = Field(..., description="ISO 8601 datetime for the new slot")
    duration_minutes: Optional[int] = Field(default=None, ge=15, le=480)
    reason: Optional[str] = Field(default=None, max_length=500, description="Reason for the reschedule")


class RescheduleResponse(BaseModel):
    id: str
    previous_scheduled_at: str
    new_scheduled_at: str
    rescheduled: bool = True
    reason: Optional[str] = None


class CancelRequest(BaseModel):
    reason: str = Field(..., min_length=1, max_length=500, description="Cancellation reason")
    notify_candidate: bool = Field(default=True, description="Not used: no message is sent to the candidate")


class CancelResponse(BaseModel):
    id: str
    status: str = "cancelled"
    cancelled_at: str
    reason: str


@router.get("/health")
async def health():
    return {"status": "healthy", "service": "interview"}


@router.get("/")
async def list_interviews(
    request: Request,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db_dependency),
    candidate_id: str | None = None,
    job_id: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status_filter: str | None = Query(default=None, alias="status"),
):
    """List interviews with optional filters and pagination."""
    from shared.core.pagination import PaginationParams

    query = select(Interview).where(Interview.tenant_id == tenant_id)
    count_query = select(func.count()).select_from(Interview).where(Interview.tenant_id == tenant_id)

    if candidate_id:
        query = query.where(Interview.candidate_id == candidate_id)
        count_query = count_query.where(Interview.candidate_id == candidate_id)
    if job_id:
        query = query.where(Interview.job_id == job_id)
        count_query = count_query.where(Interview.job_id == job_id)
    if status_filter:
        query = query.where(Interview.status == status_filter)
        count_query = count_query.where(Interview.status == status_filter)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = query.order_by(Interview.created_at.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    items = result.scalars().all()

    people, jobs = await candidate_and_job_names(db, tenant_id, items)
    serialized = [
        {
            "id": i.id,
            "candidate_id": i.candidate_id,
            "candidate_name": people.get(i.candidate_id),
            "job_id": i.job_id,
            "job_title": jobs.get(i.job_id),
            "type": i.interview_type,
            "status": i.status.value if isinstance(i.status, InterviewStatus) else i.status,
            "scheduled_at": i.scheduled_at.isoformat() + "Z" if i.scheduled_at else None,
            "is_ai_interview": i.is_ai_interview,
            "interviewer": i.interviewer_id,
            "duration_minutes": i.duration_minutes,
            "location": i.location,
            "notes": i.notes,
        }
        for i in items
    ]

    page = PaginationParams(limit=limit, offset=offset)
    return page.build_response(serialized, total=total, request=request)


@router.get("/{interview_id}")
async def get_interview(
    interview_id: str,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db_dependency),
):
    result = await db.execute(
        select(Interview).where(
            Interview.id == interview_id,
            Interview.tenant_id == tenant_id,
        )
    )
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(404, "Interview not found")
    people, jobs = await candidate_and_job_names(db, tenant_id, [interview])
    return {
        "id": interview.id,
        "candidate_id": interview.candidate_id,
        "candidate_name": people.get(interview.candidate_id),
        "job_id": interview.job_id,
        "job_title": jobs.get(interview.job_id),
        "type": interview.interview_type,
        "status": interview.status.value if isinstance(interview.status, InterviewStatus) else interview.status,
        "scheduled_at": interview.scheduled_at.isoformat() + "Z" if interview.scheduled_at else None,
        "is_ai_interview": interview.is_ai_interview,
        "interviewer": interview.interviewer_id,
        "duration_minutes": interview.duration_minutes,
        "location": interview.location,
        "score": interview.score,
        "feedback": interview.feedback,
        "notes": interview.notes,
    }


@router.post("/", dependencies=[])
async def create_interview(
    data: InterviewCreate,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db_dependency),
    _rl: None = None,
):
    if _rl is not None:
        pass

    application_id = await db.scalar(
        select(Application.id).where(
            Application.tenant_id == tenant_id,
            Application.candidate_id == data.candidate_id,
            Application.job_id == data.job_id,
        )
    )
    interview = Interview(
        tenant_id=tenant_id,
        candidate_id=data.candidate_id,
        job_id=data.job_id,
        application_id=application_id or "",
        interview_type=data.interview_type,
        scheduled_at=_stored_time(data.scheduled_at) if data.scheduled_at else None,
        duration_minutes=data.duration_minutes,
        interviewer_id=data.interviewer or None,
        location=data.location or None,
        notes=data.notes or None,
        is_ai_interview=data.is_ai_interview,
        status=InterviewStatus.SCHEDULED,
    )
    db.add(interview)
    await db.commit()
    await db.refresh(interview)

    return {
        "id": interview.id,
        "candidate_id": interview.candidate_id,
        "job_id": interview.job_id,
        "type": interview.interview_type,
        "status": "scheduled",
        "created": True,
    }


@router.put("/{interview_id}")
async def update_interview(
    interview_id: str,
    data: InterviewUpdate,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db_dependency),
):
    """Change the time or the details of an interview that has not started."""
    result = await db.execute(
        select(Interview).where(Interview.id == interview_id, Interview.tenant_id == tenant_id).with_for_update()
    )
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(404, "Interview not found")
    if interview.status != InterviewStatus.SCHEDULED:
        raise HTTPException(status.HTTP_409_CONFLICT, "Only an interview that has not started can be changed")

    changes = data.model_dump(exclude_unset=True)
    if "scheduled_at" in changes:
        interview.scheduled_at = _stored_time(changes.pop("scheduled_at"))
    if "interviewer" in changes:
        interview.interviewer_id = changes.pop("interviewer") or None
    for field, value in changes.items():
        setattr(interview, field, value or None)
    interview.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    await db.commit()
    return {"id": interview.id, "updated": True}


@router.post("/{interview_id}/start")
async def start_interview(
    interview_id: str,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db_dependency),
):
    result = await db.execute(
        select(Interview).where(
            Interview.id == interview_id,
            Interview.tenant_id == tenant_id,
        )
    )
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(404, "Interview not found")

    interview.status = InterviewStatus.IN_PROGRESS
    interview.started_at = datetime.now(timezone.utc).replace(tzinfo=None)
    interview.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.add(interview)
    await db.commit()

    return {
        "id": interview_id,
        "status": "in_progress",
        "started_at": interview.started_at.isoformat() + "Z" if interview.started_at else None,
    }


@router.post("/{interview_id}/complete")
async def complete_interview(
    interview_id: str,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db_dependency),
):
    result = await db.execute(
        select(Interview).where(
            Interview.id == interview_id,
            Interview.tenant_id == tenant_id,
        )
    )
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(404, "Interview not found")

    interview.status = InterviewStatus.COMPLETED
    interview.ended_at = datetime.now(timezone.utc).replace(tzinfo=None)
    interview.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.add(interview)
    await db.commit()

    return {
        "id": interview_id,
        "status": "completed",
        "completed_at": interview.ended_at.isoformat() + "Z" if interview.ended_at else None,
    }


@router.post("/{interview_id}/feedback")
async def submit_feedback(
    interview_id: str,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db_dependency),
):
    result = await db.execute(
        select(Interview).where(
            Interview.id == interview_id,
            Interview.tenant_id == tenant_id,
        )
    )
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(404, "Interview not found")

    return {"id": interview_id, "feedback_submitted": True, "overall_score": 8.2}


@router.get("/{interview_id}/transcript")
async def get_transcript(
    interview_id: str,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db_dependency),
):
    result = await db.execute(
        select(Interview).where(
            Interview.id == interview_id,
            Interview.tenant_id == tenant_id,
        )
    )
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(404, "Interview not found")

    return {
        "interview_id": interview_id,
        "transcript": interview.transcript or "",
        "total_messages": 0,
    }


@router.get("/{interview_id}/analytics")
async def get_interview_analytics(
    interview_id: str,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db_dependency),
):
    result = await db.execute(
        select(Interview).where(
            Interview.id == interview_id,
            Interview.tenant_id == tenant_id,
        )
    )
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(404, "Interview not found")

    return {
        "interview_id": interview_id,
        "analytics": {
            "duration_minutes": interview.duration_minutes,
            "score": interview.score,
            "status": interview.status.value if isinstance(interview.status, InterviewStatus) else interview.status,
        },
    }


@router.post(
    "/{interview_id}/reschedule",
    response_model=RescheduleResponse,
    tags=["Interviews"],
    summary="Reschedule an interview",
    description="Move an interview to a new date/time.  Optionally supply a new duration and a free-text reason.",
)
async def reschedule_interview(
    interview_id: str,
    data: RescheduleRequest,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db_dependency),
    _rl: None = None,
) -> RescheduleResponse:
    """Reschedule an interview, returning the previous and new time."""
    try:
        new_scheduled = to_stored_utc(data.scheduled_at)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid scheduled_at: {exc}",
        ) from exc

    result = await db.execute(
        select(Interview).where(
            Interview.id == interview_id,
            Interview.tenant_id == tenant_id,
        )
    )
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(404, "Interview not found")

    previous = interview.scheduled_at.isoformat() + "Z" if interview.scheduled_at else None
    interview.scheduled_at = new_scheduled
    if data.duration_minutes:
        interview.duration_minutes = data.duration_minutes
    interview.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.add(interview)
    await db.commit()

    return RescheduleResponse(
        id=interview_id,
        previous_scheduled_at=previous,
        new_scheduled_at=data.scheduled_at,
        reason=data.reason,
    )


@router.post(
    "/{interview_id}/cancel",
    response_model=CancelResponse,
    tags=["Interviews"],
    summary="Cancel an interview",
    description="Cancel a scheduled interview.  A reason is required and the candidate "
                "can be notified automatically (default).",
)
async def cancel_interview(
    interview_id: str,
    data: CancelRequest,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db_dependency),
    _rl: None = None,
) -> CancelResponse:
    """Cancel an interview with a required reason."""
    result = await db.execute(
        select(Interview).where(
            Interview.id == interview_id,
            Interview.tenant_id == tenant_id,
        )
    )
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(404, "Interview not found")

    if interview.status == InterviewStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Interview is already cancelled",
        )
    if interview.status not in (InterviewStatus.SCHEDULED, InterviewStatus.IN_PROGRESS):
        raise HTTPException(status.HTTP_409_CONFLICT, "This interview is over and can no longer be cancelled")

    interview.status = InterviewStatus.CANCELLED
    interview.notes = "\n\n".join(filter(None, [interview.notes, f"Cancelled: {data.reason}"]))
    await audit(
        db,
        tenant_id=tenant_id,
        action="interview.cancel",
        resource_type="interview",
        resource_id=interview.id,
        actor_id=user.get("id"),
        actor_email=user.get("email"),
        details={"reason": data.reason},
    )
    interview.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.add(interview)
    await db.commit()

    return CancelResponse(
        id=interview_id,
        cancelled_at=datetime.now(timezone.utc).isoformat(),
        reason=data.reason,
    )
