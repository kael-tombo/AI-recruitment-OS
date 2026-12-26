"""Screening Service. Withheld: it scored people without reading anything about their work.

The model received a name, contact details and a location. When it failed, the
person got a score of 0 and "NO_MATCH", as if someone had compared them.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from shared.auth.dependencies import require_tenant_id
from shared.core.withheld import withheld

router = APIRouter(dependencies=[Depends(require_tenant_id)])

_REASON = "Scores came from a name and contact details, and a failed model call counted as no match."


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
