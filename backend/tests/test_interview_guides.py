"""A model drafts the questions, rules point at problems, a named person approves.

The platform here is a stand-in, as in test_resume_slice.py. It shows how AIROS
behaves, not that a real model writes good questions.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel

import main
from apps.brain_service.main import optional_brain_client
from shared.brain import BrainClient, tasks
from shared.brain.config import get_brain_config
from shared.core.database import get_db_dependency
from shared.core.models.interview_guide import InterviewGuide
from shared.core.models.recruitment import Job
from shared.interview_guides.checks import check_guide
from shared.interview_guides.service import KIND
from tests.test_resume_slice import CONFIG, Platform
from tests.test_review import _auth

URL = "/api/v1/interview-guides"
CRITERIA = ["Runs PostgreSQL in production", "Leads an incident"]


def _q(criterion=CRITERIA[0], question="Tell me about a slow query you fixed.", **extra):
    return {"criterion": criterion, "question": question, "look_for": "Names the query and the result", "follow_up": None, **extra}


GOOD = [_q(), _q(CRITERIA[1], "Walk me through the last incident you led.")]
DRAFTED = {"questions": [_q(2, GOOD[1]["question"]), _q(1)]}


@pytest_asyncio.fixture
async def world(monkeypatch):
    monkeypatch.setattr("shared.brain.client._BACKOFF_SECONDS", 0)
    monkeypatch.setattr(tasks.due_for_check, "__defaults__", (timedelta(0),))
    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    platform = Platform()

    async def db():
        async with sessions() as session:
            yield session
            await session.commit()

    async def brain():
        async with BrainClient(CONFIG, transport=httpx.MockTransport(platform)) as client:
            yield client

    async with sessions() as session:
        session.add_all([
            Job(id="j1", tenant_id="t1", title="Engineer", description="Keep it running. Ask hr@example.com", required_skills=json.dumps(CRITERIA)),
            Job(id="j2", tenant_id="t1", title="No criteria", description="x"),
        ])
        await session.commit()
    route = next(r for r in main.app.routes if r.path == URL and "POST" in r.methods)
    overrides = main.app.dependency_overrides
    overrides[route.dependencies[0].dependency] = lambda: None  # the rate limit has its own tests
    overrides.update({get_db_dependency: db, optional_brain_client: brain, get_brain_config: lambda: CONFIG})
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test", headers=_auth()) as http:
        http.platform, http.sessions = platform, sessions
        yield http
    overrides.clear()
    await engine.dispose()


def _finish(platform, output):
    platform.finish(output)
    for run in platform.runs.values():
        run["steps"][0]["stepId"] = "draft"


def _start(http, origin="ai", job="j1", **kw):
    return http.post(URL, json={"job_id": job, "origin": origin, "language": "en"}, **kw)


async def _guides(http, **kw):
    return (await http.get(URL, params={"job_id": "j1"}, **kw)).json()


async def test_a_draft_becomes_a_guide_only_when_a_person_approves_it(world):
    started = await _start(world)
    assert started.status_code == 202 and started.json()["status"] == "running", started.text
    _finish(world.platform, DRAFTED)
    body = await _guides(world)
    assert body["approved"] is None
    assert body["draft"]["questions"] == GOOD and body["draft"]["warnings"] == []  # in the order of the criteria

    path = f"{URL}/{started.json()['id']}"
    approved = await world.post(f"{path}/approve", json={"questions": GOOD})
    assert approved.status_code == 200, approved.text
    assert (approved.json()["version"], approved.json()["approved_by_name"], approved.json()["origin"]) == (1, "u1@example.com", "ai")
    body = await _guides(world)
    assert body["draft"] is None and body["approved"]["questions"] == GOOD
    # An approved guide is what applicants were asked: it never changes.
    assert (await world.put(f"{path}/questions", json={"questions": []})).status_code == 409
    assert (await world.delete(path)).status_code == 409


async def test_the_platform_gets_the_job_and_no_person(world):
    await _start(world)
    sent = json.loads(next(r for r in world.platform.requests if r.url.path == "/v1/runs").content)
    assert set(sent["input"]) == {"job_title", "job_description", "criteria", "language", "correlationId"}
    everything = json.dumps(sent)
    assert "hr@example.com" not in everything and "u1" not in everything


@pytest.mark.parametrize("output", [
    {"questions": [_q(3)]},  # no such criterion
    {"questions": []},
    {"questions": [_q(1) | {"score": 9}]},
    "Sure! Here are some questions",
])
async def test_an_unusable_result_is_discarded_and_can_be_retried(world, output):
    await _start(world)
    _finish(world.platform, output)
    draft = (await _guides(world))["draft"]
    assert draft["status"] == "failed" and draft["questions"] == [] and draft["error"]
    assert (await world.post(f"{URL}/{draft['id']}/approve", json={"questions": GOOD})).status_code == 409
    assert (await _start(world)).status_code == 202


async def test_warnings_must_be_accepted_by_the_person_who_approves(world):
    guide = (await _start(world, "person")).json()
    assert guide["status"] == "succeeded" and guide["questions"] == []
    path = f"{URL}/{guide['id']}"
    asked = [_q(question="Are you married, and do you have children?")]
    saved = (await world.put(f"{path}/questions", json={"questions": asked})).json()
    assert {(w["code"], w["topic"]) for w in saved["warnings"]} == {("no_question", None), ("protected_topic", "family")}
    refused = await world.post(f"{path}/approve", json={"questions": asked})
    assert refused.status_code == 409 and refused.json()["detail"]["code"] == "guide_warnings"
    assert (await world.post(f"{path}/approve", json={"questions": asked, "accept_warnings": True})).status_code == 200


async def test_a_new_version_retires_the_old_one_and_keeps_it(world):
    for expected in (1, 2):
        guide = (await _start(world, "person")).json()
        assert (await world.post(f"{URL}/{guide['id']}/approve", json={"questions": GOOD})).json()["version"] == expected
    assert (await _guides(world))["approved"]["version"] == 2
    async with world.sessions() as session:
        rows = (await session.execute(select(InterviewGuide).order_by(InterviewGuide.version))).scalars().all()
    assert [bool(r.retired_at) for r in rows] == [True, False]


async def test_a_changed_job_shows_up_on_the_approved_guide(world):
    guide = (await _start(world, "person")).json()
    await world.post(f"{URL}/{guide['id']}/approve", json={"questions": GOOD})
    async with world.sessions() as session:
        (await session.get(Job, "j1")).required_skills = json.dumps([CRITERIA[0], "Writes runbooks"])
        await session.commit()
    warnings = (await _guides(world))["approved"]["warnings"]
    assert [(w["code"], w["criterion"]) for w in warnings] == [("no_question", "Writes runbooks"), ("not_in_job", CRITERIA[1])]


async def test_one_draft_at_a_time_and_discarding_stops_the_run(world):
    first = (await _start(world)).json()
    assert (await _start(world)).status_code == 409 and len(world.platform.runs) == 1
    assert (await world.delete(f"{URL}/{first['id']}")).status_code == 204
    assert world.platform.runs["run_1"]["status"] == "cancelled"
    assert (await _guides(world))["draft"] is None
    assert (await _start(world, job="j2")).status_code == 422  # nothing to ask about


async def test_roles_and_tenants(world):
    guide = (await _start(world, "person")).json()
    path = f"{URL}/{guide['id']}"
    interviewer, stranger, candidate = _auth("interviewer"), _auth(tenant="t2"), _auth("candidate")
    seen = await _guides(world, headers=interviewer)
    assert seen["draft"] is None and seen["can_edit"] is False
    assert (await _start(world, headers=interviewer)).status_code == 403
    for headers, code in ((interviewer, 403), (stranger, 404), (candidate, 403)):
        assert (await world.post(f"{path}/approve", json={"questions": GOOD}, headers=headers)).status_code == code
        assert (await world.delete(path, headers=headers)).status_code == code
    assert (await world.get(URL, params={"job_id": "j1"}, headers=stranger)).status_code == 404


async def test_without_the_platform_a_person_can_still_write_one(world):
    async def off():
        yield None

    main.app.dependency_overrides[optional_brain_client] = off
    refused = await _start(world)
    assert refused.status_code == 503 and refused.json()["detail"]["code"] == "ai_unavailable"
    assert (await _start(world, "person")).status_code == 202


async def test_the_reconciler_collects_a_result_nobody_waited_for(world):
    await _start(world)
    _finish(world.platform, DRAFTED)
    async with BrainClient(CONFIG, transport=httpx.MockTransport(world.platform)) as client:
        assert await tasks.reconcile(world.sessions, client, KIND, after=timedelta(0)) == 1
    async with world.sessions() as session:
        assert (await session.execute(select(InterviewGuide.status))).scalar_one() == "succeeded"


async def test_deleting_the_job_deletes_its_guides(world):
    await _start(world, "person")
    assert (await world.delete("/api/v1/jobs/j1")).status_code == 200
    async with world.sessions() as session:
        assert (await session.execute(select(func.count()).select_from(InterviewGuide))).scalar_one() == 0


@pytest.mark.parametrize(("question", "topic"), [
    ("How old are you?", "age"),
    ("Quelle est votre langue maternelle ?", "origin"),
    ("Avez-vous des problèmes de santé ?", "health"),
    ("What was your current salary at that company?", "past_pay"),
    ("How do you handle data that ages badly?", None),
    ("Tell me how you managed a migration to a new region.", None),
    ("How would you design a form for a school with many pupils?", None),
])
def test_protected_topics(question, topic):
    class Asked:
        criterion, follow_up = "c", None

    Asked.question = question
    assert [w.topic for w in check_guide([Asked], ["c"])] == ([topic] if topic else [])


async def test_a_postponed_run_says_when_it_goes_on(world):
    """Seen with the real platform: every model allowance was spent, for over an hour."""
    await _start(world)
    run = world.platform.runs["run_1"]

    def step(status, wait):
        at = (datetime.now(timezone.utc) + wait).isoformat().replace("+00:00", "Z")
        run["steps"] = [{"stepId": "draft", "kind": "agent", "status": status, "availableAt": at}]
        return at

    at = step("ready", timedelta(minutes=70))
    draft = (await _guides(world))["draft"]
    assert (draft["status"], draft["error"]) == ("running", None)
    assert draft["waiting_until"] == at.removesuffix("Z")  # UTC, like every other time here

    step("ready", timedelta(seconds=2))  # an ordinary retry is not worth a message
    assert (await _guides(world))["draft"]["waiting_until"] is None

    step("ready", timedelta(minutes=70))
    assert (await _guides(world))["draft"]["waiting_until"]
    world.platform.fail_with = httpx.ConnectError("down")
    draft = (await _guides(world))["draft"]
    assert draft["error"] and draft["waiting_until"] is None  # no longer known
    world.platform.fail_with = None
    run["steps"] = [{"stepId": "draft", "kind": "agent", "status": "running"}]
    assert (await _guides(world))["draft"]["error"] is None  # the outage is over

    step("ready", timedelta(minutes=70))
    await _guides(world)
    _finish(world.platform, DRAFTED)
    draft = (await _guides(world))["draft"]
    assert draft["status"] == "succeeded" and draft["waiting_until"] is None
