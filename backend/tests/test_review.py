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


# ── The status next to a candidate's name ───────────────────────────────────


def _set_status(http, status):
    return http.put("/api/v1/candidates/c1", json={"status": status})


async def _status(http):
    return (await http.get("/api/v1/candidates/c1")).json()["status"]


async def _graphql(http, sessions, query):
    from fastapi import FastAPI
    from strawberry.fastapi import GraphQLRouter

    from apps.graphql_api.main import make_context_getter, schema

    app = FastAPI()
    app.include_router(GraphQLRouter(schema, context_getter=make_context_getter(sessions)), prefix="/g")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers=_auth()) as client:
        return (await client.post("/g", json={"query": query})).json()


@pytest.mark.parametrize("status", ["offer", "hired", "rejected"])
async def test_nobody_sets_a_decided_status_by_hand(http, sessions, status):
    single = await _set_status(http, status)
    bulk = await http.post("/api/v1/bulk/candidates/update-status", json={"ids": ["c1"], "status": status})
    assert (single.status_code, bulk.status_code) == (409, 409), (single.text, bulk.text)
    for query in (
        f'mutation {{ updateCandidate(input: {{id: "c1", status: "{status}"}}) {{ id }} }}',
        f'mutation {{ createCandidate(input: {{email: "z@example.com", fullName: "Z", status: "{status}"}}) {{ id }} }}',
    ):
        assert (await _graphql(http, sessions, query))["errors"][0]["extensions"]["code"] == "decision_required"
    assert await _status(http) == "new"


async def test_open_statuses_can_still_be_set_by_hand(http):
    assert (await _set_status(http, "contacted")).status_code == 200
    assert await _status(http) == "contacted"
    assert (await _set_status(http, "active")).status_code == 422


async def test_the_status_follows_the_decision_and_cannot_be_undone_by_hand(http):
    assert (await _decide(http, "offer")).status_code == 201
    assert await _status(http) == "offer"
    assert (await _set_status(http, "offer")).status_code == 200  # an edit form sends it back unchanged
    assert (await _set_status(http, "withdrawn")).status_code == 409
    bulk = await http.post("/api/v1/bulk/candidates/update-status", json={"ids": ["c1"], "status": "new"})
    assert bulk.json()["status"] != "completed"
    assert await _status(http) == "offer"
    assert (await _decide(http, "interview", since="offer")).status_code == 201
    assert await _status(http) == "interviewing"


async def test_one_rejection_does_not_reject_someone_with_another_open_application(http, sessions):
    async with sessions() as session:
        session.add(Job(id="j2", tenant_id="t1", title="Analyst", description="x"))
        await session.commit()
    await _decide(http, "rejected")
    assert await _status(http) == "rejected"
    applied = await http.post("/api/v1/candidates/c1/apply", json={"job_id": "j2"})
    assert applied.status_code == 201, applied.text
    assert await _status(http) == "new"
    await http.delete(f"/api/v1/candidates/c1/applications/{applied.json()['id']}")
    assert await _status(http) == "rejected"


async def test_an_old_status_that_no_application_supports_can_be_corrected(http, sessions):
    async with sessions() as session:
        (await session.get(Candidate, "c1")).status = "hired"
        await session.commit()
    assert (await _set_status(http, "new")).status_code == 200
    assert await _status(http) == "new"


async def test_bulk_delete_also_erases_the_evidence_and_the_decisions(http, sessions):
    await http.post(f"{URL}/a1/evidence", json=EVIDENCE)
    await _decide(http)
    deleted = await http.post("/api/v1/bulk/candidates/delete", json={"ids": ["c1"]})
    assert deleted.json()["status"] == "completed", deleted.text
    async with sessions() as session:
        for table in (Application, ApplicationEvidence, HiringDecision):
            assert (await session.execute(select(table))).first() is None


async def test_offers_and_interviews_carry_names_from_the_same_tenant_only(http, sessions):
    from shared.core.models.interview import Interview
    from shared.core.models.offer import Offer

    async with sessions() as session:
        session.add(Candidate(id="c9", tenant_id="t2", email="b@example.com", full_name="Other Tenant"))
        for person in ("c1", "c9"):
            session.add(Offer(id=f"o-{person}", tenant_id="t1", candidate_id=person, job_id="j1"))
            session.add(Interview(id=f"i-{person}", tenant_id="t1", application_id="a1", candidate_id=person, job_id="j1", interview_type="video"))
        await session.commit()
    for url in ("/api/v1/offers", "/api/v1/interviews/"):
        rows = {row["candidate_id"]: row for row in (await http.get(url)).json()["data"]}
        assert (rows["c1"]["candidate_name"], rows["c1"]["job_title"]) == ("Alex Doe", "Engineer")
        assert not rows["c9"]["candidate_name"]
    assert (await http.get("/api/v1/offers/o-c1")).json()["candidate_name"] == "Alex Doe"
    assert (await http.get("/api/v1/interviews/i-c1")).json()["candidate_name"] == "Alex Doe"


async def test_signing_out_works_for_a_browser_that_keeps_no_refresh_token(http):
    assert (await http.post("/api/v1/auth/logout")).status_code == 200


# ── Merging two records of one person ───────────────────────────────────────


async def _duplicate(sessions, *applications, **primary):
    """c2 duplicates c1. Each application is (id, job, stage)."""
    async with sessions() as session:
        if primary:
            (await session.get(Application, "a1")).stage = primary["stage"]
        session.add_all([
            Candidate(id="c2", tenant_id="t1", email="a2@example.com", full_name="Alex Doe"),
            Job(id="j2", tenant_id="t1", title="Analyst", description="x", applicants_count=1),
            *[Application(id=i, tenant_id="t1", candidate_id="c2", job_id=job, stage=stage) for i, job, stage in applications],
        ])
        (await session.get(Job, "j1")).applicants_count = 2
        await session.commit()


def _merge(http):
    return http.post("/api/v1/candidates/merge", json={"primary_id": "c1", "secondary_id": "c2"})


def _decide_on(http, application, to, since="applied"):
    return http.post(f"{URL}/{application}/decisions", json={"from_stage": since, "to_stage": to, "reason": REASON})


async def test_merging_keeps_the_applications_the_decisions_and_the_rest(http, sessions):
    from shared.core.models.compliance import ConsentRecord
    from shared.core.models.interview import Interview
    from shared.core.models.offer import Offer

    await _duplicate(sessions, ("a2", "j2", "applied"))
    async with sessions() as session:
        session.add_all([
            Interview(id="i2", tenant_id="t1", application_id="a2", candidate_id="c2", job_id="j2", interview_type="video"),
            Offer(id="o2", tenant_id="t1", candidate_id="c2", job_id="j2"),
            ConsentRecord(id="k2", tenant_id="t1", candidate_id="c2", purpose="marketing", granted=False),
        ])
        await session.commit()
    assert (await _decide_on(http, "a2", "hired")).status_code == 201
    merged = await _merge(http)
    assert merged.status_code == 200, merged.text
    assert merged.json()["applications_moved"] == 1
    review = (await http.get(f"{URL}/a2")).json()
    assert review["candidate_id"] == "c1" and review["decisions"][0]["reason"] == REASON
    assert await _status(http) == "hired"
    async with sessions() as session:
        for table, key in ((Interview, "i2"), (Offer, "o2"), (ConsentRecord, "k2")):
            assert (await session.get(table, key)).candidate_id == "c1"


@pytest.mark.parametrize(
    ("ours", "theirs", "kept"),
    [("applied", "interview", "a2"), ("interview", "applied", "a1"), ("interview", "rejected", "a2"), ("rejected", "interview", "a1")],
)
async def test_two_applications_to_one_job_become_one_with_all_the_evidence(http, sessions, ours, theirs, kept):
    await _duplicate(sessions, ("a2", "j1", theirs), stage=ours)
    for application in ("a1", "a2"):
        assert (await http.post(f"{URL}/{application}/evidence", json=EVIDENCE)).status_code == 201
    assert (await _merge(http)).status_code == 200
    rows = (await http.get(URL)).json()["data"]
    assert [row["id"] for row in rows] == [kept]
    assert len((await http.get(f"{URL}/{kept}")).json()["evidence"]) == 2
    async with sessions() as session:
        assert (await session.get(Job, "j1")).applicants_count == 1


async def test_two_decisions_for_one_job_stop_the_merge(http, sessions):
    await _duplicate(sessions, ("a2", "j1", "applied"), ("a3", "j2", "applied"))
    await _decide_on(http, "a1", "rejected")
    await _decide_on(http, "a2", "offer")
    refused = await _merge(http)
    assert refused.status_code == 409 and "both_decided" in refused.text
    assert {row["candidate_id"] for row in (await http.get(URL)).json()["data"]} == {"c1", "c2"}


async def test_the_shortlist_is_kept_beside_other_tags_and_survives_a_merge(http, sessions):
    async def shortlisted():
        listed = (await http.get("/api/v1/candidates/")).json()["data"]
        return (await http.get("/api/v1/candidates/c1")).json()["shortlisted"], {r["id"]: r["shortlisted"] for r in listed}["c1"]

    await http.post("/api/v1/bulk/candidates/add-tag", json={"ids": ["c1"], "tag": "priority"})
    for on in (True, False):
        assert (await http.put("/api/v1/candidates/c1", json={"shortlisted": on})).status_code == 200
        assert await shortlisted() == (on, on)
    async with sessions() as session:
        assert json.loads((await session.get(Candidate, "c1")).tags) == ["priority"]
    await _duplicate(sessions)
    await http.put("/api/v1/candidates/c2", json={"shortlisted": True})
    assert (await _merge(http)).json()["primary"]["shortlisted"] is True


async def test_an_interview_time_with_a_zone_is_kept_as_the_same_moment(http):
    body = {"candidate_id": "c1", "job_id": "j1", "interview_type": "video", "scheduled_at": "2027-03-01T10:00:00+03:00"}
    created = await http.post("/api/v1/interviews/", json=body)
    assert created.status_code == 200, created.text
    url = f"/api/v1/interviews/{created.json()['id']}"
    assert (await http.get(url)).json()["scheduled_at"] == "2027-03-01T07:00:00Z"
    moved = await http.post(f"{url}/reschedule", json={"scheduled_at": "2027-03-01T10:00:00-05:00"})
    assert moved.status_code == 200, moved.text
    assert (await http.get(url)).json()["scheduled_at"] == "2027-03-01T15:00:00Z"
    assert (await http.post("/api/v1/interviews/", json={**body, "scheduled_at": "tomorrow"})).status_code == 422


async def test_an_interview_keeps_its_details_and_can_change_until_it_starts(http, sessions):
    from shared.core.models.interview import Interview

    details = {"duration_minutes": 45, "interviewer": "Sam Lee, Kim Roe", "location": "Room 4", "notes": "Bring the ticket"}
    body = {"candidate_id": "c1", "job_id": "j1", "interview_type": "video", "is_ai_interview": False,
            "scheduled_at": "2027-03-01T10:00:00Z", **details}
    created = await http.post("/api/v1/interviews/", json=body)
    assert created.status_code == 200, created.text
    url = f"/api/v1/interviews/{created.json()['id']}"
    listed = (await http.get("/api/v1/interviews/")).json()["data"][0]
    assert {key: listed[key] for key in details} == details
    async with sessions() as session:
        assert (await session.get(Interview, created.json()["id"])).application_id == "a1"

    changed = await http.put(url, json={"interview_type": "onsite", "location": "", "scheduled_at": "2027-03-02T12:00:00+02:00"})
    assert changed.status_code == 200, changed.text
    now = (await http.get(url)).json()
    assert (now["type"], now["location"], now["scheduled_at"]) == ("onsite", None, "2027-03-02T10:00:00Z")
    assert now["notes"] == details["notes"] and now["duration_minutes"] == 45
    assert len((await http.get("/api/v1/interviews/")).json()["data"]) == 1
    for bad in ({"scheduled_at": "soon"}, {"duration_minutes": 5}, {"interview_type": ""}):
        assert (await http.put(url, json=bad)).status_code == 422

    async with sessions() as session:
        (await session.get(Interview, now["id"])).tenant_id = "t2"
        await session.commit()
    assert (await http.put(url, json={"notes": "x"})).status_code == 404
    async with sessions() as session:
        (await session.get(Interview, now["id"])).tenant_id = "t1"
        await session.commit()
    await http.post(f"{url}/start")
    assert (await http.put(url, json={"notes": "x"})).status_code == 409
