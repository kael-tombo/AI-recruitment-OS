"""Everything a workspace holds about one candidate, in a form the candidate may read.

It reads the rows that erasure deletes, so a table cannot be in one and not in the
other. Other people are protected as in ADR 0015: a reference is named but not
quoted, and a colleague is "workspace". The person who decided is named.
"""
from __future__ import annotations

import enum
import json
from datetime import date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.core.models.application import Application
from shared.core.models.assessment import Question
from shared.core.models.candidate import Candidate, CandidateProfile, Skill
from shared.core.models.compliance import DataExportRequest
from shared.core.models.recruitment import Job
from shared.core.models.review import ApplicationEvidence, DecisionLetter, HiringDecision
from shared.core.models.tag import Tag
from shared.core.models.webhook import WebhookDelivery
from shared.gdpr.candidate import rows_about

#: Told to the reader of every export.
LEFT_OUT = [
    "The resume file: download it from the candidate's page.",
    "The text of a reference, and the names of colleagues: they belong to other people.",
    "The right answers of an assessment.",
    "Earlier exports and copies of events sent to other systems: they repeat what is here.",
    "The audit trail: it is about what the workspace did.",
    "Copies outside AIROS, such as sent email, video recordings and backups.",
]

_SKIPPED_TABLES = (DataExportRequest, WebhookDelivery)
_NEVER = {
    "tenant_id", "code_hash", "embedding_id", "resume_file_id",
    "room_url", "recording_url", "recording_provider_id", "provider_recording_id", "author_name", "text_added_by_name",
}
_ANSWERS = {"correct_answer", "explanation"}  # of a question; an evaluation's explanation is shown
#: Shown as "candidate" or "workspace", never as an id.
_PEOPLE = {
    "user_id", "created_by", "author_id", "decided_by", "interviewer_id", "reviewer_id",
    "referrer_user_id", "sender_id", "recipient_id",
}


def _plain(value: Any) -> Any:
    if isinstance(value, enum.Enum):
        return value.value
    return value.isoformat() if isinstance(value, (datetime, date)) else value


def _without_references(snapshot: Any) -> Any:
    """The evidence as it was when someone decided, without what other people said."""
    rows = json.loads(snapshot) if isinstance(snapshot, str) else snapshot
    return [
        {
            "criterion": row["criterion"],
            "evidence": [
                {"source": item["source"], "supports": item["supports"], "excerpt": None if item["source"] == "reference" else item["excerpt"]}
                for item in row["evidence"]
            ],
        }
        for row in rows
    ]


def _row(row: Any, candidate_id: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for attribute in type(row).__mapper__.column_attrs:
        name, value = attribute.columns[0].name, getattr(row, attribute.key)
        if name in _NEVER or (isinstance(row, Question) and name in _ANSWERS):
            continue
        if name in _PEOPLE and value is not None:
            value = "candidate" if value == candidate_id else "workspace"
        out[name] = _plain(value)
    if isinstance(row, ApplicationEvidence) and out["source"] == "reference":
        out["excerpt"] = None
    if isinstance(row, HiringDecision):
        out["evidence_snapshot"] = _without_references(row.evidence_snapshot)
    return out


async def export_candidate(db: AsyncSession, candidate: Candidate) -> dict[str, Any]:
    id_, tenant_id = candidate.id, candidate.tenant_id
    applications = select(Application.id).where(Application.candidate_id == id_, Application.tenant_id == tenant_id)
    decisions = select(HiringDecision.id).where(HiringDecision.application_id.in_(applications))
    sources = (
        (Application, Application.id.in_(applications)),
        (ApplicationEvidence, ApplicationEvidence.application_id.in_(applications)),
        (HiringDecision, HiringDecision.id.in_(decisions)),
        (DecisionLetter, DecisionLetter.decision_id.in_(decisions)),
        *rows_about(id_, tenant_id),
    )
    records: dict[str, list[dict[str, Any]]] = {}
    for model, condition in sources:
        if model in _SKIPPED_TABLES:
            continue
        rows = (await db.execute(select(model).where(condition))).scalars().all()
        if rows:
            records[model.__tablename__] = [_row(row, id_) for row in rows]

    def used(column: str) -> set[str]:
        return {row[column] for rows in records.values() for row in rows if row.get(column)}

    names: dict[str, dict[str, str]] = {}
    for key, model, label, column in (
        ("jobs", Job, Job.title, "job_id"), ("skills", Skill, Skill.name, "skill_id"), ("tags", Tag, Tag.name, "tag_id"),
    ):
        found = await db.execute(select(model.id, label).where(model.id.in_(used(column)), model.tenant_id == tenant_id))
        names[key] = {found_id: name for found_id, name in found.tuples()}

    profiles = records.pop(CandidateProfile.__tablename__, [])
    return {"candidate": _row(candidate, id_), "profile": profiles[0] if profiles else None, "records": records, "names": names}
