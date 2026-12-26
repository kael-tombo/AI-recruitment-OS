"""The sign-in endpoints of the deployed app."""

from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from shared.core.database import get_db_dependency

pytestmark = [pytest.mark.integration, pytest.mark.auth]

AUTH = "/api/v1/auth"
PERSON = {"email": "new.user@example.com", "full_name": "New User", "password": "SecurePass123!", "role": "candidate"}


@pytest_asyncio.fixture
async def client(db_engine):
    """The deployed app, on an empty database."""
    from main import app

    factory = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)

    async def _db():
        async with factory() as session:
            yield session
            await session.commit()

    app.dependency_overrides[get_db_dependency] = _db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.pop(get_db_dependency, None)


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    assert (await client.get("/health")).status_code == 200


@pytest.mark.asyncio
async def test_register_then_sign_in_then_renew(client: AsyncClient):
    resp = await client.post(f"{AUTH}/register", json=PERSON)
    assert resp.status_code in (200, 201), resp.text

    wrong = await client.post(f"{AUTH}/login", json={"email": PERSON["email"], "password": "WrongPassword123!"})
    assert wrong.status_code == 401

    login = await client.post(f"{AUTH}/login", json={"email": PERSON["email"], "password": PERSON["password"]})
    assert login.status_code == 200, login.text

    renewed = await client.post(f"{AUTH}/refresh", json={"refresh_token": login.json()["refresh_token"]})
    assert renewed.status_code == 200, renewed.text
    assert renewed.json()["access_token"]


@pytest.mark.asyncio
@pytest.mark.parametrize("change", [{"email": "not-an-email"}, {"password": "short"}, {"full_name": None}])
async def test_register_refuses_bad_input(client: AsyncClient, change: dict):
    resp = await client.post(f"{AUTH}/register", json={**PERSON, **change})
    assert resp.status_code in (400, 422)


@pytest.mark.asyncio
async def test_nobody_can_sign_up_as_staff(client: AsyncClient):
    resp = await client.post(f"{AUTH}/register", json={**PERSON, "role": "recruiter"})
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_unknown_account_and_bad_tokens_are_refused(client: AsyncClient):
    login = await client.post(f"{AUTH}/login", json={"email": "nobody@example.com", "password": "WrongPassword123!"})
    assert login.status_code == 401
    assert (await client.post(f"{AUTH}/refresh", json={"refresh_token": "some-token"})).status_code == 401
    assert (await client.post(f"{AUTH}/mfa/enable", json={"user_id": "x"})).status_code == 401
    assert (await client.post(f"{AUTH}/mfa/verify", json={"user_id": "x", "code": "123456"})).status_code == 401
