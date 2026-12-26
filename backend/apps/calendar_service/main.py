"""Google and Outlook calendars. Not built: every route answers 501.

The first version simulated the connection, invented meetings for people who had
no calendar, and returned links to events that did not exist.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from shared.core.withheld import withheld

Provider = Literal["google", "outlook"]


class HealthResponse(BaseModel):
    status: str = "healthy"
    service: str = "calendar"
    providers: list[str] = []


router = APIRouter()


def _withhold() -> None:
    withheld("calendar_integration", "Withheld until a real Google or Microsoft calendar can be connected.")


@router.get("/health", response_model=HealthResponse, tags=["Calendar"])
async def health() -> HealthResponse:
    return HealthResponse()


@router.get("/connect/{provider}", tags=["Calendar"], summary="Connect a calendar")
async def connect_calendar(provider: Provider):
    _withhold()


@router.get("/callback/{provider}", tags=["Calendar"], summary="Finish connecting a calendar")
async def calendar_callback(provider: Provider):
    _withhold()


@router.get("/connections", tags=["Calendar"], summary="List connected calendars")
async def list_connections():
    _withhold()


@router.delete("/disconnect/{provider}", tags=["Calendar"], summary="Disconnect a calendar")
async def disconnect_calendar(provider: Provider):
    _withhold()


@router.get("/events", tags=["Calendar"], summary="List calendar events")
async def list_events():
    _withhold()


@router.post("/interviews/{interview_id}/sync", tags=["Calendar"], summary="Copy an interview to a calendar")
async def sync_interview(interview_id: str):
    _withhold()


@router.delete("/interviews/{interview_id}/sync", tags=["Calendar"], summary="Remove an interview from a calendar")
async def unsync_interview(interview_id: str):
    _withhold()


@router.get("/availability", tags=["Calendar"], summary="Free and busy times")
async def get_availability():
    _withhold()
