"""A person takes a copy of their data, then erases their account, without asking an admin."""
from __future__ import annotations

import json

import pytest
from sqlalchemy import func, select

from shared.core.models.assessment_session import AssessmentSession
from shared.core.models.compliance import AuditEntry
from shared.core.models.identity import User, UserRole
from shared.core.models.resume_intelligence import ResumeDocument
from shared.core.models.support import SupportMessage, SupportTicket
from tests.test_registration_boundary import PASSWORD, _bearer, _register, app  # noqa: F401 - app is a fixture

ME = "/api/v1/auth/me"


async def _sign_up(app, email="lanto@example.com"):  # noqa: F811
    assert (await _register(app, email)).status_code == 200
    answer = await app.http.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert answer.status_code == 200, answer.text
    async with app.sessions() as session:
        user = (await session.execute(select(User).where(User.email == email))).scalar_one()
    return user, _bearer(answer.json()["access_token"]), answer.json()["refresh_token"]


async def _add_data(app, user):  # noqa: F811
    async with app.sessions() as session:
        session.add_all([
            ResumeDocument(id=f"d-{user.id}", tenant_id=user.tenant_id, owner_user_id=user.id, file_name="cv.txt", content_type="text/plain",
                           size_bytes=1, sha256=user.id, content=b"x", text="Moved reports to PostgreSQL", text_status="extracted"),
            AssessmentSession(tenant_id=user.tenant_id, user_id=user.id, problem_id="p1"),
            SupportTicket(id=f"t-{user.id}", tenant_id=user.tenant_id, created_by=user.id, subject="Help", description="My phone is lost",
                          priority="low", category="other", assigned_to="operator-7"),
        ])
        await session.flush()
        session.add(SupportMessage(ticket_id=f"t-{user.id}", author="operator-7", is_staff=True, body="We can help"))
        await session.commit()


async def test_a_person_gets_a_copy_of_their_data_and_of_nobody_elses(app):  # noqa: F811
    user, token, _ = await _sign_up(app)
    other, _, _ = await _sign_up(app, "other@example.com")
    await _add_data(app, user)
    await _add_data(app, other)

    answer = await app.http.get(f"{ME}/export", headers=token)
    assert answer.status_code == 200, answer.text
    copy, written = answer.json(), json.dumps(answer.json())
    assert copy["user"]["email"] == "lanto@example.com"
    assert copy["resumes"][0]["text"] == "Moved reports to PostgreSQL"
    assert copy["support_messages"][0]["author"] == "support"
    assert len(copy["assessment_sessions"]) == 1
    for secret in (other.id, "other@example.com", "operator-7", "hashed_password", "refresh_token_hash"):
        assert secret not in written, secret


async def test_a_person_erases_their_account_with_their_password(app):  # noqa: F811
    user, token, refresh = await _sign_up(app)
    other, other_token, _ = await _sign_up(app, "other@example.com")
    await _add_data(app, user)
    await _add_data(app, other)

    wrong = await app.http.post(f"{ME}/erase", headers=token, json={"password": "not-it"})
    assert wrong.status_code == 401
    assert (await app.http.get(ME, headers=token)).status_code == 200  # nothing was erased

    assert (await app.http.post(f"{ME}/erase", headers=token, json={"password": PASSWORD})).status_code == 200

    async with app.sessions() as session:
        for model, owner in ((ResumeDocument, "owner_user_id"), (AssessmentSession, "user_id"), (SupportTicket, "created_by")):
            assert (await session.execute(select(getattr(model, owner)))).scalars().all() == [other.id], model.__tablename__
        assert await session.scalar(select(func.count()).select_from(SupportMessage)) == 1
        assert await session.get(User, user.id) is None
        proof = (await session.execute(select(AuditEntry).where(AuditEntry.action == "user.erased_own_account"))).scalar_one()
        assert (proof.resource_id, proof.actor_id, proof.actor_email) == (user.id, None, None)
        trail = (await session.execute(select(AuditEntry))).scalars().all()
        assert "lanto@example.com" not in str([entry.model_dump() for entry in trail])

    assert (await app.http.post("/api/v1/auth/refresh", json={"refresh_token": refresh})).status_code == 401
    assert (await app.http.post("/api/v1/auth/login", json={"email": user.email, "password": PASSWORD})).status_code == 401
    assert (await app.http.get(ME, headers=other_token)).status_code == 200
    assert (await _register(app, user.email)).status_code == 200  # the address is free again


@pytest.mark.parametrize("role", [role for role in UserRole if role != UserRole.CANDIDATE])
async def test_an_employers_account_is_not_erased_from_here(app, role):  # noqa: F811
    user, token, _ = await _sign_up(app)
    async with app.sessions() as session:
        (await session.get(User, user.id)).role = role  # the token still says candidate: the database decides
        await session.commit()
    assert (await app.http.post(f"{ME}/erase", headers=token, json={"password": PASSWORD})).status_code == 403
    assert (await app.http.get(f"{ME}/export", headers=token)).status_code == 403
    async with app.sessions() as session:
        assert await session.get(User, user.id) is not None


async def test_a_stranger_gets_nothing(app):  # noqa: F811
    assert (await app.http.get(f"{ME}/export")).status_code == 401
    assert (await app.http.post(f"{ME}/erase", json={"password": PASSWORD})).status_code == 401
    assert (await app.http.get(f"{ME}/export", headers=_bearer("airos_not_a_session"))).status_code == 401
