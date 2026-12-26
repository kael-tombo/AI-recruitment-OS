"""Intelligent Scheduling Service — AI-powered interview scheduling."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field
from shared.core.withheld import withheld

_WITHHELD_CAPABILITY = "schedule_optimization"
_WITHHELD_REASON = (
    "Suggested times ignored every calendar. Withheld until real availability is used."
)


# ── Request Models ──────────────────────────────────────────────────────────────

class SuggestRequest(BaseModel):
    candidate_id: str = Field(..., description="Candidate identifier")
    job_id: str = Field(..., description="Job identifier")
    interview_type: str = Field(default="technical", description="Type of interview")
    preferred_dates: list[str] | None = Field(None, description="Preferred dates (ISO format)")
    duration_minutes: int = Field(default=60, description="Interview duration in minutes")


class OptimizeRequest(BaseModel):
    interviews: list[dict[str, Any]] = Field(default_factory=list, description="Interviews to schedule")
    constraints: dict[str, Any] | None = Field(None, description="Scheduling constraints")


class AvailabilitySetRequest(BaseModel):
    interviewer_id: str = Field(..., description="Interviewer identifier")
    available_slots: list[dict[str, Any]] = Field(default_factory=list)
    busy_slots: list[dict[str, Any]] = Field(default_factory=list)


# ── Response Models ─────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str = "healthy"
    service: str = "scheduling"


# ── Router ──────────────────────────────────────────────────────────────────────

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["Scheduling"])
async def health():
    return HealthResponse()


@router.post("/suggest", tags=["Scheduling"], summary="Suggest interview times")
async def suggest_slots(data: SuggestRequest):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.post("/optimize", tags=["Scheduling"], summary="Optimize interview schedule")
async def optimize_schedule(data: OptimizeRequest):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.get("/availability/{interviewer_id}", tags=["Scheduling"], summary="Get interviewer availability")
async def get_availability(interviewer_id: str):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.post("/availability", tags=["Scheduling"], summary="Set interviewer availability")
async def set_availability(data: AvailabilitySetRequest):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)
