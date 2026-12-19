"""A person reviews evidence per criterion, then signs the decision. No other way in."""
from __future__ import annotations

import json

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel

import main
from shared.core.database import get_db_dependency
from shared.core.models.application import Application
from shared.core.models.candidate import Candidate
from shared.core.models.recruitment import Job
from shared.core.models.review import ApplicationEvidence, HiringDecision
from shared.core.security import create_access_token

URL = "/api/v1/reviews"
EVIDENCE = {"criterion": "PostgreSQL", "source": "resume", "excerpt": "Moved the billing service to PostgreSQL"}
REASON = "Shown in production work, confirmed in the interview."


def _auth(role="recruiter", tenant="t1", sub="u1"):
    token = create_access_token({"sub": sub, "email": f"{sub}@example.com", "role": role, "tenant_id": tenant})
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def sessions():
    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def db():
        async with factory() as session:
            yield session
            await session.commit()

    async with factory() as session:
        session.add_all([
            Candidate(id="c1", tenant_id="t1", email="a@example.com", full_name="Alex Doe"),
            Job(id="j1", tenant_id="t1", title="Engineer", description="x", required_skills=json.dumps(["PostgreSQL", "Incidents"])),
            Application(id="a1", tenant_id="t1", candidate_id="c1", job_id="j1"),
        ])
        await session.commit()
    main.app.dependency_overrides[get_db_dependency] = db
    yield factory
    main.app.dependency_overrides.clear()
    await engine.dispose()


@pytest_asyncio.fixture
async def http(sessions):
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test", headers=_auth()) as client:
        yield client


def _decide(http, to="rejected", since="applied", reason=REASON, headers=None):
    return http.post(f"{URL}/a1/decisions", json={"from_stage": since, "to_stage": to, "reason": reason}, headers=headers)


async def test_the_queue_counts_criteria_that_have_evidence(http):
    for _ in range(2):
        assert (await http.post(f"{URL}/a1/evidence", json=EVIDENCE)).status_code == 201
    body = (await http.get(URL)).json()
    assert body["total"] == 1 and body["by_stage"]["applied"] == 1 and body["by_stage"]["hired"] == 0
    assert (body["data"][0]["criteria_with_evidence"], body["data"][0]["criteria_total"]) == (1, 2)
    assert (await http.get(URL, params={"stage": "hired"})).json()["total"] == 0


async def test_a_decision_keeps_the_evidence_as_it_was_including_the_gaps(http):
    evidence = (await http.post(f"{URL}/a1/evidence", json=EVIDENCE)).json()
    decided = await _decide(http, "offer")
    assert decided.status_code == 201, decided.text
    assert (await http.delete(f"{URL}/a1/evidence/{evidence['id']}")).status_code == 204
    review = (await http.get(f"{URL}/a1")).json()
    assert review["stage"] == "offer" and review["evidence"] == []
    decision = review["decisions"][0]
    assert decision["reason"] == REASON and decision["decided_by_name"] == "u1@example.com"
    kept = {row["criterion"]: row["evidence"] for row in decision["evidence_snapshot"]}
    assert kept["PostgreSQL"][0]["excerpt"] == EVIDENCE["excerpt"] and kept["Incidents"] == []


@pytest.mark.parametrize("stage", ["offer", "hired", "rejected"])
async def test_no_other_endpoint_moves_someone_into_a_decided_stage(http, stage):
    single = await http.put("/api/v1/candidates/c1/applications/a1/stage", json={"stage": stage})
    bulk = await http.post("/api/v1/jobs/j1/applications/bulk-stage", json={"application_ids": ["a1"], "stage": stage})
    for answer in (single, bulk):
        assert answer.status_code == 409 and answer.json()["detail"]["code"] == "decision_required"
    assert (await http.get(f"{URL}/a1")).json()["stage"] == "applied"


async def test_reopening_a_rejection_needs_a_reason_too(http):
    assert (await _decide(http)).status_code == 201
    assert (await http.put("/api/v1/candidates/c1/applications/a1/stage", json={"stage": "screening"})).status_code == 409
    assert (await _decide(http, "screening", "rejected")).status_code == 201
    assert [d["to_stage"] for d in (await http.get(f"{URL}/a1")).json()["decisions"]] == ["screening", "rejected"]


async def test_a_stale_screen_a_thin_reason_and_a_plain_move_are_refused(http):
    assert (await _decide(http, since="interview")).status_code == 409
    assert (await _decide(http, reason="   no          thanks    ")).status_code == 422
    assert (await _decide(http, "screening")).status_code == 422
    assert (await http.post(f"{URL}/a1/evidence", json=EVIDENCE | {"criterion": "Age"})).status_code == 422


async def test_roles_and_tenants(http):
    stranger, candidate, interviewer = _auth(tenant="t2"), _auth("candidate"), _auth("interviewer", sub="u2")
    assert (await http.get(URL, headers=stranger)).json()["total"] == 0
    assert (await http.get(f"{URL}/a1", headers=stranger)).status_code == 404
    assert (await http.post(f"{URL}/a1/evidence", json=EVIDENCE, headers=stranger)).status_code == 404
    assert (await _decide(http, headers=stranger)).status_code == 404
    for path in (URL, f"{URL}/a1"):
        assert (await http.get(path, headers=candidate)).status_code == 403
    mine = (await http.post(f"{URL}/a1/evidence", json=EVIDENCE)).json()
    assert (await http.delete(f"{URL}/a1/evidence/{mine['id']}", headers=interviewer)).status_code == 403
    assert (await http.delete(f"{URL}/a1/evidence/{mine['id']}", headers=stranger)).status_code == 404
    assert (await http.post(f"{URL}/a1/evidence", json=EVIDENCE, headers=interviewer)).status_code == 201
    assert (await _decide(http, headers=interviewer)).status_code == 403


@pytest.mark.parametrize("path", ["/api/v1/candidates/c1", "/api/v1/candidates/c1/applications/a1", "/api/v1/jobs/j1"])
async def test_erasing_the_source_erases_what_was_written_about_the_person(http, sessions, path):
    await http.post(f"{URL}/a1/evidence", json=EVIDENCE)
    await _decide(http)
    assert (await http.delete(path)).status_code in (200, 204)
    async with sessions() as db:
        for table in (Application, ApplicationEvidence, HiringDecision):
            assert (await db.execute(select(table))).first() is None


async def test_evidence_survives_a_change_of_criteria(http):
    await http.post(f"{URL}/a1/evidence", json=EVIDENCE)
    assert (await http.put("/api/v1/jobs/j1", json={"required_skills": ["Incidents"]})).status_code == 200
    review = (await http.get(f"{URL}/a1")).json()
    assert review["criteria"] == ["Incidents", "PostgreSQL"] and review["criteria_total"] == 1
    snapshot = (await _decide(http)).json()["evidence_snapshot"]
    assert [row["criterion"] for row in snapshot] == ["Incidents", "PostgreSQL"]


async def test_job_list_counts_criteria(http):
    jobs = (await http.get("/api/v1/jobs/")).json()["data"]
    assert {job["id"]: job["criteria_count"] for job in jobs}["j1"] == 2
