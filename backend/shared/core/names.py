"""Names to show next to the ids of candidates and jobs."""
from __future__ import annotations

from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.core.models.candidate import Candidate
from shared.core.models.recruitment import Job


async def candidate_and_job_names(
    db: AsyncSession, tenant_id: str, rows: Iterable
) -> tuple[dict[str, str], dict[str, str]]:
    """Names by candidate id and titles by job id, for rows that carry both ids. Same tenant only."""
    rows = list(rows)
    if not rows:
        return {}, {}
    people = await db.execute(
        select(Candidate.id, Candidate.full_name).where(
            Candidate.tenant_id == tenant_id, Candidate.id.in_({row.candidate_id for row in rows})
        )
    )
    jobs = await db.execute(
        select(Job.id, Job.title).where(Job.tenant_id == tenant_id, Job.id.in_({row.job_id for row in rows}))
    )
    return dict(people.tuples().all()), dict(jobs.tuples().all())
