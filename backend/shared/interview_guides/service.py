"""Business state for interview guides. The run itself is driven by ``shared.brain.tasks``."""
from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from shared.brain import tasks
from shared.core.models.interview_guide import InterviewGuide
from shared.core.models.recruitment import Job
from shared.interview_guides.workflow import GUIDE_AGENT, GUIDE_WORKFLOW, MAX_CRITERIA, MAX_QUESTIONS, STEP_ID
from shared.resume_intelligence.evidence import redact_contacts

MAX_DESCRIPTION = 12_000


class _Drafted(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    criterion: int = Field(ge=1, le=MAX_CRITERIA)
    question: str = Field(min_length=10, max_length=500)
    look_for: str = Field(min_length=5, max_length=800)
    follow_up: str | None = Field(max_length=500)


class GuideOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    questions: list[_Drafted] = Field(min_length=1, max_length=MAX_QUESTIONS)


def job_criteria(job: Job) -> list[str]:
    try:
        raw = json.loads(job.required_skills or "[]")
    except ValueError:
        raw = []
    return list(dict.fromkeys(str(item).strip() for item in raw if str(item).strip()))


async def _read_input(session: AsyncSession, guide: InterviewGuide) -> dict[str, Any] | None:
    job = await session.get(Job, guide.job_id)
    if job is None:
        return None
    # The job only: no applicant, no colleague. A description can hold a contact address.
    return {
        "job_title": redact_contacts(job.title),
        "job_description": redact_contacts(job.description)[:MAX_DESCRIPTION],
        "criteria": [{"number": n, "text": redact_contacts(c)} for n, c in enumerate(guide.criteria, 1)],
        "language": guide.language,
    }


async def _store_output(session: AsyncSession, guide: InterviewGuide, output: Any) -> bool:
    drafted = GuideOutput.model_validate(output).questions
    if any(q.criterion > len(guide.criteria) for q in drafted):
        raise ValueError("a question names a criterion that does not exist")
    guide.questions = [
        {**q.model_dump(), "criterion": guide.criteria[q.criterion - 1], "follow_up": q.follow_up or None}
        for q in sorted(drafted, key=lambda q: q.criterion)
    ]
    return True


KIND = tasks.TaskKind(
    name="interview-guide",
    model=InterviewGuide,
    agent=GUIDE_AGENT,
    workflow=GUIDE_WORKFLOW,
    step_id=STEP_ID,
    gone="The job was deleted.",
    read_input=_read_input,
    store_output=_store_output,
)
