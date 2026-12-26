"""Talent Intelligence Service — Market insights and analytics."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel
from shared.core.withheld import withheld

_WITHHELD_CAPABILITY = "labour_market_data"
_WITHHELD_REASON = (
    "Figures had no source. Withheld until licensed, dated sources are connected."
)


router = APIRouter()


class HealthResponse(BaseModel):
    status: str = "healthy"
    service: str = "talent-intelligence"


@router.get("/health", response_model=HealthResponse, tags=["Talent Intelligence"])
async def health():
    return HealthResponse()


@router.get("/market", tags=["Talent Intelligence"], summary="Get talent market insights")
async def get_market_insights():
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.get("/competitors", tags=["Talent Intelligence"], summary="Get competitor hiring analysis")
async def get_competitor_analysis():
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.get("/salary", tags=["Talent Intelligence"], summary="Get salary benchmarks for a role")
async def get_salary_benchmarks(role: str = "software_engineer"):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.get("/pool", tags=["Talent Intelligence"], summary="Get talent pool analytics")
async def get_talent_pool():
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)
