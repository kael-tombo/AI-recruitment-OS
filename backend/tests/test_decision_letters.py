"""The person a decision is about reads the record itself, answers once, and gets a named reply."""
from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy import func, select

from apps.decision_letter_service.main import _limiter
from shared.audit.legacy import AuditEntry
from shared.brain.tasks import now
from shared.core.models.notification import Notification
from shared.core.models.review import DecisionLetter, erase_applications
from shared.middleware.rate_limit import _InMemoryBackend
from tests.test_review import EVIDENCE, REASON, _auth, _decide, http, sessions  # noqa: F401 - fixtures

URL = "/api/v1/decision-letters"
REVIEW = "/api/v1/reviews/a1"
ANSWER = "I led two incident reviews in 2024. Can you look at that again?"


@pytest.fixture(autouse=True)
def _fresh_limit(monkeypatch):
    monkeypatch.setattr(_limiter, "_backend", _InMemoryBackend())


async def _letter(http, **evidence):  # noqa: F811
    await http.post(f"{REVIEW}/evidence", json=EVIDENCE | evidence)
    decision = (await _decide(http)).json()
    created = await http.post(URL, json={"decision_id": decision["id"]})
    assert created.status_code == 201, created.text
    return created.json()


def _public(http, action, **body):  # noqa: F811
    """As a first-time visitor: no account and no cookie, only the code."""
    return http.post(f"{URL}/{action}", json=body, headers={"Authorization": ""})


async def test_the_candidate_reads_the_record_answers_and_gets_a_named_reply(http, sessions):  # noqa: F811
    letter = await _letter(http)
    opened = await _public(http, "open", code=letter["code"])
    assert opened.status_code == 200, opened.text
    body = opened.json()
    assert (body["candidate_name"], body["job_title"], body["outcome"]) == ("Alex Doe", "Engineer", "rejected")
    assert body["reason"] == REASON and body["decided_by_name"] == "u1@example.com" and body["replaced"] is False
    shown = {row["criterion"]: row["evidence"] for row in body["criteria"]}
    assert shown["PostgreSQL"][0]["excerpt"] == EVIDENCE["excerpt"] and shown["Incidents"] == []  # the gap is shown too

    assert (await http.post(f"{URL}/{letter['id']}/reply", json={"reply": "x" * 30})).status_code == 409  # nothing to reply to
    assert (await _public(http, "answer", code=letter["code"], answer=ANSWER)).status_code == 200
    assert (await _public(http, "answer", code=letter["code"], answer=ANSWER + " And again")).status_code == 409
    seen = (await http.get(REVIEW)).json()
    assert seen["decisions"][0]["letter"]["answer"] == ANSWER and seen["stage"] == "rejected"  # an answer moves nothing
    async with sessions() as session:
        note = (await session.execute(select(Notification))).scalar_one()
    assert (note.user_id, note.tenant_id, note.link) == ("u1", "t1", "/dashboard/reviews/a1") and ANSWER not in note.message

    waiting = (await http.get(f"{URL}/waiting")).json()
    assert [(w["application_id"], w["candidate_name"]) for w in waiting] == [("a1", "Alex Doe")]
    assert (await http.get(f"{URL}/waiting", headers=_auth(tenant="t2"))).json() == []
    assert (await http.get(f"{URL}/waiting", headers=_auth("candidate"))).status_code == 403

    reply = "We read it again. The two reviews were not in your file."
    assert (await http.post(f"{URL}/{letter['id']}/reply", json={"reply": reply})).json()["replied_by_name"] == "u1@example.com"
    assert (await http.post(f"{URL}/{letter['id']}/reply", json={"reply": reply})).status_code == 409
    assert (await _public(http, "open", code=letter["code"])).json()["reply"] == reply
    assert (await http.get(f"{URL}/waiting")).json() == []
    async with sessions() as session:
        actions = set((await session.execute(select(AuditEntry.action))).scalars())
    assert {"decision_letter.created", "decision_letter.replied"} <= actions


async def test_a_reference_is_named_but_not_quoted_and_no_colleague_is_named(http):  # noqa: F811
    letter = await _letter(http, source="reference")
    text = (await _public(http, "open", code=letter["code"])).text
    assert '"source":"reference"' in text and EVIDENCE["excerpt"] not in text and "author" not in text


async def test_a_code_stops_when_replaced_closed_or_expired(http, sessions):  # noqa: F811
    first = await _letter(http)
    await _public(http, "answer", code=first["code"], answer=ANSWER)
    decision = (await http.get(REVIEW)).json()["decisions"][0]["id"]
    second = (await http.post(URL, json={"decision_id": decision})).json()
    assert second["id"] == first["id"] and second["answer"] == ANSWER
    assert (await _public(http, "open", code=first["code"])).status_code == 404
    assert (await _public(http, "open", code=second["code"])).status_code == 200

    assert len((await http.get(f"{URL}/waiting")).json()) == 1
    assert (await http.post(f"{URL}/{first['id']}/revoke")).json()["revoked_at"]
    assert (await http.get(f"{URL}/waiting")).json() == []  # a reply would reach nobody
    assert (await _public(http, "open", code=second["code"])).status_code == 404
    third = (await http.post(URL, json={"decision_id": decision})).json()
    async with sessions() as session:
        row = await session.get(DecisionLetter, first["id"])
        assert third["code"] not in row.model_dump_json()
        row.expires_at = now() - timedelta(seconds=1)
        await session.commit()
    assert (await _public(http, "open", code=third["code"])).status_code == 404
    assert (await _public(http, "answer", code=third["code"], answer=ANSWER)).status_code == 404


async def test_an_old_decision_says_that_a_newer_one_exists(http):  # noqa: F811
    letter = await _letter(http)
    await _decide(http, "screening", "rejected")
    assert (await _public(http, "open", code=letter["code"])).json()["replaced"] is True


async def test_who_may_write_to_the_candidate(http):  # noqa: F811
    letter = await _letter(http)
    decision = (await http.get(REVIEW)).json()["decisions"][0]["id"]
    for headers, code in ((_auth("interviewer"), 403), (_auth("candidate"), 403), (_auth(tenant="t2"), 404)):
        assert (await http.post(URL, json={"decision_id": decision}, headers=headers)).status_code == code
        for action, body in (("revoke", None), ("reply", {"reply": "x" * 30})):
            assert (await http.post(f"{URL}/{letter['id']}/{action}", json=body, headers=headers)).status_code == code
    assert (await _public(http, "open", code="guess")).status_code == 404


async def test_guessing_is_slowed_down(http):  # noqa: F811
    answers = [(await _public(http, "open", code=f"guess{i}")).status_code for i in range(21)]
    assert answers == [404] * 20 + [429]


async def test_erasing_the_application_erases_the_letter(http, sessions):  # noqa: F811
    letter = await _letter(http)
    async with sessions() as session:
        await erase_applications(session, "t1")
        await session.commit()
        assert (await session.execute(select(func.count()).select_from(DecisionLetter))).scalar_one() == 0
    assert (await _public(http, "open", code=letter["code"])).status_code == 404
