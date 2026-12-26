"""A person decides who reads their claims, for how long, and sees who did."""
from __future__ import annotations

from datetime import timedelta

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel

import main
from shared.brain.tasks import now
from shared.core.database import get_db_dependency
from shared.core.models.claim_share import ClaimShare, ClaimShareItem, ClaimShareView
from shared.core.models.identity import User
from shared.core.models.resume_intelligence import BrainErasureObligation, ResumeClaim, ResumeDocument, ResumeExtraction
from shared.core.models.tenant import Tenant
from shared.gdpr import delete_user_data, export_user_data
from tests.test_review import _auth

URL = "/api/v1/shares"
OWNER = _auth("candidate", "home", "lanto")
RECRUITER = _auth("recruiter", "acme", "rita")


def _claim(id_, review="accepted", evidence="quoted", **extra):
    return ResumeClaim(id=id_, tenant_id="home", owner_user_id="lanto", document_id="d1", extraction_id="e1", position=int(id_[1:]),
                       kind="skill", label=f"Skill {id_}", quote=f"quote {id_}", evidence_status=evidence, review_status=review, **extra)


@pytest_asyncio.fixture
async def http():
    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def db():
        async with sessions() as session:
            yield session

    async with sessions() as session:
        session.add_all([
            User(id="lanto", tenant_id="home", email="lanto@example.com", full_name="Lanto Example", hashed_password="x"),
            User(id="rita", tenant_id="acme", email="rita@example.com", full_name="Rita Reader", hashed_password="x"),
            Tenant(id="acme", name="Acme", slug="acme"),
            ResumeDocument(id="d1", tenant_id="home", owner_user_id="lanto", file_name="cv.pdf", content_type="application/pdf",
                           size_bytes=1, sha256="a", content=b"x", text="t", text_status="extracted"),
            ResumeExtraction(id="e1", tenant_id="home", document_id="d1", requested_by="lanto", consented_at=now(),
                             workflow_id="w", workflow_version=1, brain_run_id="run_1", status="succeeded"),
            _claim("c1"), _claim("c2", "corrected", corrected_label="Better words"), _claim("c3", "pending"),
            _claim("c4", "rejected"), _claim("c5", evidence="unsupported"),
        ])
        await session.commit()
    main.app.dependency_overrides[get_db_dependency] = db
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
        client.sessions = sessions
        yield client
    main.app.dependency_overrides.clear()
    await engine.dispose()


def _share(http, claims=("c1", "c2", "c5"), headers=OWNER, **extra):
    return http.post(URL, json={"recipient": "Acme, Rita", "claim_ids": list(claims), **extra}, headers=headers)


def _open(http, code, headers=RECRUITER):
    return http.post(f"{URL}/open", json={"code": code}, headers=headers)


async def test_the_reader_sees_the_chosen_claims_and_the_owner_sees_the_reader(http):
    created = await _share(http, show_quotes=True)
    assert created.status_code == 201, created.text
    shown = (await _open(http, created.json()["code"])).json()
    assert shown["owner_name"] == "Lanto Example"
    assert [(c["label"], c["evidence"], c["quote"]) for c in shown["claims"]] == [
        ("Skill c1", "resume_states_it", "quote c1"),
        ("Better words", "own_statement", None),  # the quote was for the old wording
        ("Skill c5", "own_statement", None),
    ]
    [share] = (await http.get(URL, headers=OWNER)).json()
    assert share["claims"] == 3 and "code" not in share
    assert [(v["viewer_name"], v["workspace_name"]) for v in share["views"]] == [("Rita Reader", "Acme")]


async def test_quotes_stay_private_unless_chosen_and_the_code_is_not_stored(http):
    code = (await _share(http)).json()["code"]
    assert all(c["quote"] is None for c in (await _open(http, code)).json()["claims"])
    async with http.sessions() as session:
        row = (await session.execute(select(ClaimShare))).scalar_one()
    assert code not in str(row.model_dump())


async def test_only_confirmed_claims_of_your_own_can_be_shared(http):
    offered = [c["id"] for c in (await http.get(f"{URL}/claims", headers=OWNER)).json()]
    assert offered == ["c1", "c2", "c5"]
    for claims in (["c3"], ["c4"], ["c1", "nope"]):
        assert (await _share(http, claims)).status_code == 422
    other = _auth("candidate", "elsewhere", "mallory")
    assert (await _share(http, ["c1"], other)).status_code == 422
    assert (await http.get(f"{URL}/claims", headers=other)).json() == []


async def test_a_stopped_an_expired_and_a_wrong_code_look_the_same(http):
    stopped, expired = [(await _share(http)).json() for _ in range(2)]
    assert (await http.post(f"{URL}/{stopped['id']}/revoke", headers=RECRUITER)).status_code == 404
    assert (await http.post(f"{URL}/{stopped['id']}/revoke", headers=OWNER)).json()["active"] is False
    async with http.sessions() as session:
        (await session.get(ClaimShare, expired["id"])).expires_at = now() - timedelta(seconds=1)
        await session.commit()
    answers = [await _open(http, code) for code in (stopped["code"], expired["code"], "guess")]
    assert {a.status_code for a in answers} == {404} and len({a.text for a in answers}) == 1


async def test_a_claim_the_owner_rejects_later_disappears_for_the_reader(http):
    code = (await _share(http)).json()["code"]
    await http.patch("/api/v1/resumes/d1/claims/c1", json={"decision": "rejected"}, headers=OWNER)
    assert "Skill c1" not in (await _open(http, code)).text


async def test_a_candidate_or_a_visitor_cannot_open_a_code(http):
    code = (await _share(http)).json()["code"]
    assert (await _open(http, code, _auth("candidate", "x", "x"))).status_code == 403
    assert (await http.post(f"{URL}/open", json={"code": code})).status_code in (401, 403)


async def test_deleting_the_resume_empties_the_share(http):
    code = (await _share(http)).json()["code"]
    assert (await http.delete("/api/v1/resumes/d1", headers=OWNER)).status_code == 200
    assert (await _open(http, code)).json()["claims"] == []


async def test_erasing_the_account_erases_resumes_and_shares(http):
    await _open(http, (await _share(http)).json()["code"])
    async with http.sessions() as session:
        exported = await export_user_data(session, "lanto", "home")
        assert [len(exported[k]) for k in ("resumes", "resume_claims", "claim_shares")] == [1, 5, 1]
        assert await delete_user_data(session, "lanto", "home")
        await session.commit()
        for model in (ResumeDocument, ResumeClaim, ResumeExtraction, ClaimShare, ClaimShareItem, ClaimShareView):
            assert (await session.execute(select(func.count()).select_from(model))).scalar_one() == 0, model
        # The copy on the AI platform is written down, not forgotten.
        assert (await session.execute(select(BrainErasureObligation.brain_run_id))).scalars().all() == ["run_1"]


async def test_erasing_a_reader_removes_their_name_from_the_list(http):
    await _open(http, (await _share(http)).json()["code"])
    async with http.sessions() as session:
        await delete_user_data(session, "rita", "acme")
        await session.commit()
    [share] = (await http.get(URL, headers=OWNER)).json()
    assert share["views"][0]["viewer_name"] == "Deleted account"
