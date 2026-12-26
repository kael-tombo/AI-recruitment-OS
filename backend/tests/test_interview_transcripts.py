"""A transcript exists only while the candidate agrees, and a quote only if it is in the transcript."""
from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy import select

from apps.interview_transcript_service.main import _limiter
from shared.audit.legacy import AuditEntry
from shared.brain.tasks import now
from shared.core.models.interview import Interview, InterviewStatus
from shared.core.models.interview_transcript import InterviewTranscript
from shared.core.models.notification import Notification
from shared.core.models.review import ApplicationEvidence
from shared.middleware.rate_limit import _InMemoryBackend
from tests.test_review import _auth, _decide, http, sessions  # noqa: F401 - fixtures

URL = "/api/v1/interview-transcripts"
TEXT = "Interviewer: What did you move?\nAlex: I moved the billing service\nto PostgreSQL in one weekend."
QUOTE = {
    "criterion": "PostgreSQL", "quote": "I moved the billing service to postgresql",
    "excerpt": "Did the move alone, and explained the order of the steps.",
}


@pytest.fixture(autouse=True)
async def _ready(monkeypatch, sessions):  # noqa: F811
    monkeypatch.setattr(_limiter, "_backend", _InMemoryBackend())
    async with sessions() as session:
        session.add(Interview(id="i1", tenant_id="t1", application_id="a1", candidate_id="c1", job_id="j1", interview_type="video"))
        await session.commit()


async def _ask(http):  # noqa: F811
    asked = await http.post(URL, json={"interview_id": "i1"})
    assert asked.status_code == 201, asked.text
    return asked.json()


def _public(http, action, **body):  # noqa: F811
    """As a first-time visitor: no account and no cookie, only the code."""
    return http.post(f"{URL}/{action}", json=body, headers={"Authorization": ""})


async def _with_quote(http):  # noqa: F811
    asked = await _ask(http)
    assert (await _public(http, "answer", code=asked["code"], agree=True)).json()["state"] == "agreed"
    assert (await http.put(f"{URL}/{asked['id']}/text", json={"text": TEXT})).status_code == 200
    added = await http.post(f"{URL}/{asked['id']}/evidence", json=QUOTE)
    assert added.status_code == 201, added.text
    return asked


async def test_no_text_is_kept_before_the_candidate_agrees(http):  # noqa: F811
    assert (await http.get(URL, params={"interview_id": "i1"})).json()["state"] == "not_asked"
    asked = await _ask(http)
    put = lambda: http.put(f"{URL}/{asked['id']}/text", json={"text": TEXT})  # noqa: E731
    assert (await put()).status_code == 409
    assert (await _public(http, "answer", code=asked["code"], agree=False)).json()["state"] == "refused"
    assert (await put()).status_code == 409
    assert (await _public(http, "answer", code=asked["code"], agree=True)).json()["state"] == "agreed"  # changed their mind
    assert (await put()).status_code == 200
    assert (await put()).status_code == 409  # the quotes of the first text would point at nothing
    shown = (await _public(http, "open", code=asked["code"])).json()
    assert (shown["candidate_name"], shown["job_title"], shown["text"]) == ("Alex Doe", "Engineer", TEXT)


async def test_a_quote_must_be_in_the_transcript(http):  # noqa: F811
    asked = await _with_quote(http)
    path = f"{URL}/{asked['id']}/evidence"
    for change, code in (
        ({"quote": "I moved the billing service to Oracle"}, 422),  # invented
        ({"criterion": "Leadership"}, 422),
        ({"excerpt": "short"}, 422),
        ({"score": 9}, 422),
    ):
        assert (await http.post(path, json=QUOTE | change)).status_code == code, change
    review = (await http.get("/api/v1/reviews/a1")).json()
    [evidence] = review["evidence"]
    assert (evidence["source"], evidence["quote"], evidence["excerpt"]) == ("interview", QUOTE["quote"], QUOTE["excerpt"])


async def test_withdrawing_erases_the_text_and_every_quote_also_after_a_decision(http, sessions):  # noqa: F811
    asked = await _with_quote(http)
    decision = (await _decide(http)).json()
    assert QUOTE["excerpt"] in str(decision) and QUOTE["quote"] not in str(decision)
    async with sessions() as session:  # long after the time to answer
        (await session.get(InterviewTranscript, asked["id"])).expires_at = now() - timedelta(days=300)
        await session.commit()

    gone = (await _public(http, "answer", code=asked["code"], agree=False)).json()
    assert (gone["state"], gone["text"]) == ("withdrawn", None)
    async with sessions() as session:
        row = await session.get(InterviewTranscript, asked["id"])
        [evidence] = (await session.execute(select(ApplicationEvidence))).scalars()
        actions = {(a.action, a.actor_id) for a in (await session.execute(select(AuditEntry))).scalars()}
        notes = list((await session.execute(select(Notification))).scalars())
    assert (row.text, evidence.quote, evidence.transcript_id) == (None, None, None) and evidence.excerpt == QUOTE["excerpt"]
    assert {("interview_transcript.asked", "u1"), ("interview_transcript.agreed", None), ("interview_transcript.withdrawn", None)} <= actions
    assert {n.user_id for n in notes} == {"u1"} and "Alex" not in "".join(n.title + n.message for n in notes)

    assert (await _public(http, "answer", code=asked["code"], agree=True)).status_code == 409  # a new yes needs a new question
    assert (await http.post(f"{URL}/{asked['id']}/evidence", json=QUOTE)).status_code == 409
    assert (await _ask(http))["state"] == "asked"


async def test_the_workspace_can_delete_the_text_and_its_quotes(http, sessions):  # noqa: F811
    asked = await _with_quote(http)
    body = (await http.delete(f"{URL}/{asked['id']}/text")).json()
    assert (body["state"], body["text"], body["evidence"]) == ("agreed", None, [])
    async with sessions() as session:
        assert (await session.execute(select(ApplicationEvidence.quote))).scalar_one() is None


async def test_a_code_stops_when_replaced_or_expired_but_not_after_a_yes(http, sessions):  # noqa: F811
    first, second = await _ask(http), await _ask(http)
    assert first["id"] == second["id"]
    assert (await _public(http, "open", code=first["code"])).status_code == 404
    async with sessions() as session:
        row = await session.get(InterviewTranscript, second["id"])
        assert second["code"] not in row.model_dump_json()
        row.expires_at = now() - timedelta(seconds=1)
        await session.commit()
    assert (await http.get(URL, params={"interview_id": "i1"})).json()["state"] == "expired"
    assert (await _public(http, "answer", code=second["code"], agree=True)).status_code == 404

    third = await _ask(http)
    await _public(http, "answer", code=third["code"], agree=True)
    assert (await http.post(URL, json={"interview_id": "i1"})).status_code == 409  # would close the link they withdraw with
    assert (await _public(http, "open", code=third["code"])).status_code == 200


async def test_who_may_use_it(http, sessions):  # noqa: F811
    asked = await _with_quote(http)
    for headers, code in ((_auth("candidate"), 403), (_auth(tenant="t2"), 404)):
        assert (await http.get(URL, params={"interview_id": "i1"}, headers=headers)).status_code == code
        assert (await http.post(URL, json={"interview_id": "i1"}, headers=headers)).status_code == code
        assert (await http.put(f"{URL}/{asked['id']}/text", json={"text": TEXT}, headers=headers)).status_code == code
        assert (await http.delete(f"{URL}/{asked['id']}/text", headers=headers)).status_code == code
        assert (await http.post(f"{URL}/{asked['id']}/evidence", json=QUOTE, headers=headers)).status_code == code
    async with sessions() as session:
        session.add(Interview(id="i2", tenant_id="t1", application_id="", candidate_id="c1", job_id="j1", interview_type="video", status=InterviewStatus.CANCELLED))
        await session.commit()
    assert (await http.post(URL, json={"interview_id": "i2"})).status_code == 409


async def test_guessing_is_slowed_down(http):  # noqa: F811
    answers = [(await _public(http, "open", code=f"guess{i}")).status_code for i in range(21)]
    assert answers == [404] * 20 + [429]
