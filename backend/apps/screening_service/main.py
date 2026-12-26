"""Screening Service. Withheld: it scored people without reading anything about their work.

The model received a name, contact details and a location. When it failed, the
person got a score of 0 and "NO_MATCH", as if someone had compared them.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlmodel import Field as SQLField
from sqlmodel import SQLModel

from shared.auth.dependencies import require_tenant_id
from shared.core.withheld import withheld

router = APIRouter(dependencies=[Depends(require_tenant_id)])

_REASON = "Scores came from a name and contact details, and a failed model call counted as no match."


class ScreeningResult(SQLModel, table=True):
    """Kept so that the table and its old rows stay erasable. Nothing writes to it."""

    __tablename__ = "screening_results"

    id: str = SQLField(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    tenant_id: str = SQLField(index=True)
    candidate_id: str = SQLField(index=True)
    job_id: str = SQLField(index=True)

    score: float
    recommendation: str
    strengths: str = "[]"
    concerns: str = "[]"
    skills_match: str = "{}"

    created_at: datetime = SQLField(
        default_factory=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )


@router.post("/screen-job/{job_id}")
async def screen_candidates_for_job(job_id: str):
    withheld("candidate_screening", _REASON)


@router.post("/screen-candidate/{candidate_id}")
async def screen_candidate_for_jobs(candidate_id: str):
    withheld("candidate_screening", _REASON)


@router.post("/batch")
async def batch_screen():
    withheld("candidate_screening", _REASON)


@router.get("/results/{job_id}")
async def get_screening_results(job_id: str):
    withheld("candidate_screening", _REASON)
