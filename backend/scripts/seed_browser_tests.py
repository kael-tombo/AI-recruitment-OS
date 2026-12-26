"""Synthetic workspaces for the browser tests. Never run this on a real database.

Usage: python scripts/seed_browser_tests.py <output.json> [count]

Every test signs in to a workspace of its own, so tests cannot disturb each
other and none of them reaches the per-person request limit.
"""
from __future__ import annotations

import asyncio
import json
import shutil
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import main  # noqa: F401  registers every table
from shared.core.config import get_settings
from shared.core.database import async_session_factory
from shared.core.models.application import Application, ApplicationStage
from shared.core.models.candidate import Candidate, CandidateStatus
from shared.core.models.identity import User, UserRole
from shared.core.models.interview import Interview
from shared.core.models.offer import Offer
from shared.core.models.recruitment import Job, JobStatus
from shared.core.models.resume_intelligence import ResumeClaim, ResumeDocument, ResumeExtraction
from shared.core.security import create_access_token, hash_password
from shared.skills.standard_names import find_standard_name

PASSWORD = "Browser-test-2026!"
PEOPLE = ("Aina Test", "Bao Sample", "Chidi Example")


def _workspace(hashed: str) -> tuple[list, list, dict]:
    tenant = f"browser-{uuid.uuid4().hex[:12]}"
    email = f"{tenant}@example.com"
    user = User(id=f"u-{tenant}", tenant_id=tenant, email=email, full_name="Test Recruiter",
                hashed_password=hashed, role=UserRole.RECRUITER, email_verified=True)
    admin = User(id=f"a-{tenant}", tenant_id=tenant, email=f"admin.{email}", full_name="Test Admin",
                 hashed_password=hashed, role=UserRole.TENANT_ADMIN, email_verified=True)
    people = [Candidate(id=str(uuid.uuid4()), tenant_id=tenant, full_name=name, location="Remote",
                        email=f"{name.split()[0].lower()}.{tenant}@example.com") for name in PEOPLE]
    people[0].status = CandidateStatus.INTERVIEWING
    job = Job(id=str(uuid.uuid4()), tenant_id=tenant, title="Support Engineer", status=JobStatus.OPEN,
              description="Synthetic job for a browser test.", applicants_count=1,
              required_skills=json.dumps(["Writes clear tickets", "Has trained someone"]))
    application = Application(id=str(uuid.uuid4()), tenant_id=tenant, candidate_id=people[0].id,
                              job_id=job.id, stage=ApplicationStage.INTERVIEW)
    tomorrow = (datetime.now(timezone.utc) + timedelta(days=1)).replace(tzinfo=None)
    interview = Interview(tenant_id=tenant, application_id=application.id, candidate_id=people[0].id,
                          job_id=job.id, interview_type="video", scheduled_at=tomorrow)
    offer = Offer(tenant_id=tenant, candidate_id=people[0].id, job_id=job.id, title=job.title)
    operator = User(id=f"o-{tenant}", tenant_id=f"operator-{tenant}", email=f"operator.{email}", full_name="Test Operator",
                    hashed_password=hashed, role=UserRole.SUPER_ADMIN, email_verified=True)
    # A person who signed up alone, with claims from a made-up resume.
    home = f"home-{tenant}"
    person = User(id=f"c-{tenant}", tenant_id=home, email=f"person.{email}", full_name="Lanto Test",
                  hashed_password=hashed, role=UserRole.CANDIDATE, email_verified=True)
    document = ResumeDocument(id=f"d-{tenant}", tenant_id=home, owner_user_id=person.id, file_name="test-resume.txt",
                              content_type="text/plain", size_bytes=1, sha256=tenant, content=b"x", text="x", text_status="extracted")
    extraction = ResumeExtraction(id=f"e-{tenant}", tenant_id=home, document_id=document.id, requested_by=person.id,
                                  consented_at=tomorrow, workflow_id="browser-test", workflow_version=1, status="succeeded")
    claims = [
        ResumeClaim(tenant_id=home, owner_user_id=person.id, document_id=document.id, extraction_id=extraction.id, position=n,
                    kind=kind, label=label, quote=quote, skill_match=find_standard_name(label) if kind == "skill" else None, evidence_status="quoted", review_status=review)
        for n, (kind, label, quote, review) in enumerate((
            ("skill", "PostgreSQL", "Moved reporting jobs to PostgreSQL", "accepted"),
            ("experience", "Backend Engineer", "Backend Engineer, Example SARL", "accepted"),
            ("skill", "Kubernetes", "Kubernetes", "pending"),
        ))
    ]
    token, admin_token, operator_token, candidate_token = (
        create_access_token({"sub": u.id, "email": u.email, "role": u.role.value, "tenant_id": u.tenant_id}, timedelta(hours=4))
        for u in (user, admin, operator, person)
    )
    return [user, admin, operator, person, *people, job, application, interview, offer], [document, extraction, claims], {
        "email": email,
        "password": PASSWORD,
        "token": token,
        "adminToken": admin_token,
        "operatorToken": operator_token,
        "candidateToken": candidate_token,
        "tenantId": tenant,
        "candidateId": people[0].id,
        "jobId": job.id,
        "interviewId": interview.id,
    }


async def seed(output: Path, count: int) -> None:
    if get_settings().is_production:
        raise SystemExit("Refused: this is a production environment.")
    hashed = hash_password(PASSWORD)
    workspaces = []
    async with async_session_factory() as db:
        for _ in range(count):
            rows, (document, extraction, claims), workspace = _workspace(hashed)
            db.add_all(rows)
            for layer in ([document], [extraction], claims):  # parents first
                db.add_all(layer)
                await db.flush()
            workspaces.append(workspace)
        await db.commit()
    shutil.rmtree(f"{output}.used", ignore_errors=True)  # marks left by tests on the previous set
    output.write_text(json.dumps(workspaces), encoding="utf-8")
    print(f"{count} workspaces")


if __name__ == "__main__":
    asyncio.run(seed(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 200))
