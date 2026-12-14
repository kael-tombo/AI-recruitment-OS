"""Dashboard Service — home-page widgets, counted from the tenant's own records.

- ``GET /api/v1/dashboard/stats``
- ``GET /api/v1/dashboard/recent-activity``
- ``GET /api/v1/dashboard/upcoming``
- ``GET /api/v1/dashboard/funnel``
- ``GET /api/v1/dashboard/widgets``

A new tenant sees zeros and empty lists. Figures that AIROS does not measure
(time to hire, satisfaction, "AI accuracy", trends) are not returned at all.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.auth.dependencies import require_tenant_id
from shared.core.database import get_db_dependency
from shared.core.models.candidate import Candidate
from shared.core.models.candidate_activity import CandidateActivity
from shared.core.models.interview import Interview, InterviewStatus
from shared.core.models.offer import Offer, OfferStatus
from shared.core.models.recruitment import Application, ApplicationStatus, Job, JobStatus

router = APIRouter()

_RANGE_DAYS = {"7d": 7, "30d": 30, "90d": 90}

# The furthest funnel stage that each live status proves.
_STAGES = ("applied", "screening", "interview", "evaluation", "offer", "hired")
_STAGE_OF_STATUS = {
    ApplicationStatus.APPLIED: 0,
    ApplicationStatus.SCREENING: 1,
    ApplicationStatus.INTERVIEW_SCHEDULED: 2,
    ApplicationStatus.INTERVIEWING: 2,
    ApplicationStatus.EVALUATION: 3,
    ApplicationStatus.SHORTLISTED: 3,
    ApplicationStatus.OFFER_PENDING: 4,
    ApplicationStatus.OFFERED: 4,
    ApplicationStatus.HIRED: 5,
    # The stage reached before these is not recorded, so only "applied" is known.
    ApplicationStatus.REJECTED: 0,
    ApplicationStatus.WITHDRAWN: 0,
}


class DashboardStats(BaseModel):
    total_candidates: int
    new_candidates_this_week: int
    open_jobs: int
    active_interviews: int
    offers_accepted_last_30_days: int
    pending_offers: int


class RecentActivity(BaseModel):
    id: str
    action: str
    description: str
    timestamp: str
    resource_type: str = "candidate"
    resource_id: str


class UpcomingItem(BaseModel):
    id: str
    type: str = "interview"
    title: str
    candidate_name: str | None = None
    job_title: str | None = None
    scheduled_at: str
    duration_minutes: int
    status: str


class FunnelStage(BaseModel):
    stage: str
    count: int
    conversion_from_previous: float | None  # None when there is nothing to divide by


class FunnelResponse(BaseModel):
    stages: list[FunnelStage]
    total_entered: int
    total_hired: int
    overall_conversion: float | None


class WidgetsResponse(BaseModel):
    stats: DashboardStats
    recent_activity: list[RecentActivity]
    upcoming: list[UpcomingItem]
    funnel: FunnelResponse


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _ratio(part: int, whole: int) -> float | None:
    return round(part / whole, 4) if whole else None


@router.get("/stats", response_model=DashboardStats, tags=["Dashboard"], summary="Counts from the tenant's records")
async def get_stats(
    tenant_id: str = Depends(require_tenant_id),
    db: AsyncSession = Depends(get_db_dependency),
) -> DashboardStats:
    async def count(model, *where) -> int:
        stmt = select(func.count()).select_from(model).where(model.tenant_id == tenant_id, *where)
        return (await db.execute(stmt)).scalar_one()

    now = _now()
    return DashboardStats(
        total_candidates=await count(Candidate),
        new_candidates_this_week=await count(Candidate, Candidate.created_at >= now - timedelta(days=7)),
        open_jobs=await count(Job, Job.status == JobStatus.OPEN),
        active_interviews=await count(
            Interview, Interview.status.in_([InterviewStatus.SCHEDULED, InterviewStatus.IN_PROGRESS])
        ),
        offers_accepted_last_30_days=await count(Offer, Offer.accepted_at >= now - timedelta(days=30)),
        pending_offers=await count(Offer, Offer.status == OfferStatus.SENT.value),
    )


@router.get("/recent-activity", response_model=list[RecentActivity], tags=["Dashboard"], summary="Latest candidate activity")
async def get_recent_activity(
    limit: int = Query(default=10, ge=1, le=50),
    tenant_id: str = Depends(require_tenant_id),
    db: AsyncSession = Depends(get_db_dependency),
) -> list[RecentActivity]:
    stmt = (
        select(CandidateActivity)
        .where(CandidateActivity.tenant_id == tenant_id)
        .order_by(CandidateActivity.created_at.desc())
        .limit(limit)
    )
    return [
        RecentActivity(
            id=row.id,
            action=row.activity_type,
            description=row.title,
            timestamp=row.created_at.isoformat(),
            resource_id=row.candidate_id,
        )
        for row in (await db.execute(stmt)).scalars()
    ]


@router.get("/upcoming", response_model=list[UpcomingItem], tags=["Dashboard"], summary="Interviews in the next 14 days")
async def get_upcoming(
    limit: int = Query(default=10, ge=1, le=50),
    tenant_id: str = Depends(require_tenant_id),
    db: AsyncSession = Depends(get_db_dependency),
) -> list[UpcomingItem]:
    now = _now()
    stmt = (
        select(Interview, Candidate.full_name, Job.title)
        .outerjoin(Candidate, (Candidate.id == Interview.candidate_id) & (Candidate.tenant_id == tenant_id))
        .outerjoin(Job, (Job.id == Interview.job_id) & (Job.tenant_id == tenant_id))
        .where(
            Interview.tenant_id == tenant_id,
            Interview.status == InterviewStatus.SCHEDULED,
            Interview.scheduled_at >= now,
            Interview.scheduled_at <= now + timedelta(days=14),
        )
        .order_by(Interview.scheduled_at)
        .limit(limit)
    )
    return [
        UpcomingItem(
            id=interview.id,
            title=interview.interview_type.replace("_", " ").capitalize(),
            candidate_name=candidate_name,
            job_title=job_title,
            scheduled_at=interview.scheduled_at.isoformat(),
            duration_minutes=interview.duration_minutes,
            status=interview.status.value,
        )
        for interview, candidate_name, job_title in (await db.execute(stmt)).all()
    ]


@router.get("/funnel", response_model=FunnelResponse, tags=["Dashboard"], summary="Applications by furthest known stage")
async def get_funnel(
    time_range: str = Query(default="30d", pattern="^(7d|30d|90d)$"),
    tenant_id: str = Depends(require_tenant_id),
    db: AsyncSession = Depends(get_db_dependency),
) -> FunnelResponse:
    since = _now() - timedelta(days=_RANGE_DAYS[time_range])
    stmt = (
        select(Application.status, func.count())
        .where(Application.tenant_id == tenant_id, Application.applied_at >= since)
        .group_by(Application.status)
    )
    reached = [0] * len(_STAGES)
    for status, count in (await db.execute(stmt)).all():
        for stage in range(_STAGE_OF_STATUS[ApplicationStatus(status)] + 1):
            reached[stage] += count
    return FunnelResponse(
        stages=[
            FunnelStage(
                stage=name,
                count=reached[i],
                conversion_from_previous=_ratio(reached[i], reached[i - 1] if i else reached[0]),
            )
            for i, name in enumerate(_STAGES)
        ],
        total_entered=reached[0],
        total_hired=reached[-1],
        overall_conversion=_ratio(reached[-1], reached[0]),
    )


@router.get("/widgets", response_model=WidgetsResponse, tags=["Dashboard"], summary="All widgets in one response")
async def get_widgets(
    tenant_id: str = Depends(require_tenant_id),
    db: AsyncSession = Depends(get_db_dependency),
) -> WidgetsResponse:
    return WidgetsResponse(
        stats=await get_stats(tenant_id=tenant_id, db=db),
        recent_activity=await get_recent_activity(limit=8, tenant_id=tenant_id, db=db),
        upcoming=await get_upcoming(limit=8, tenant_id=tenant_id, db=db),
        funnel=await get_funnel(time_range="30d", tenant_id=tenant_id, db=db),
    )
