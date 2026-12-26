"""The coding session endpoints of the deployed app."""

from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from shared.core.database import get_db_dependency
from shared.core.security import create_access_token

pytestmark = [pytest.mark.integration, pytest.mark.ppe]

PPE = "/api/v1/ppe/sessions"
RECRUITER = {
    "Authorization": "Bearer "
    + create_access_token({"sub": "r-1", "email": "r@example.com", "role": "recruiter", "tenant_id": "t-1"})
}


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
async def test_sessions_need_a_signed_in_person(client: AsyncClient):
    nobody = {"Authorization": "Bearer not-a-token"}
    assert (await client.post(PPE, json={}, headers=nobody)).status_code == 401
    assert (await client.get(f"{PPE}/any", headers=nobody)).status_code == 401


@pytest.mark.asyncio
async def test_creating_a_session_checks_its_input(client: AsyncClient):
    assert (await client.post(PPE, json={}, headers=RECRUITER)).status_code == 422


@pytest.mark.asyncio
async def test_an_unknown_session_gives_nothing_away(client: AsyncClient):
    assert (await client.get(f"{PPE}/unknown", headers=RECRUITER)).status_code in (403, 404)
    for action in ("start", "hint", "complete"):
        resp = await client.post(f"{PPE}/unknown/{action}", headers=RECRUITER)
        assert resp.status_code in (403, 404, 501), (action, resp.text)


@pytest.mark.asyncio
async def test_code_is_never_run_without_a_runner(client: AsyncClient):
    resp = await client.post(
        f"{PPE}/unknown/execute", json={"code": "print('hello')", "language": "python"}, headers=RECRUITER
    )
    assert resp.status_code in (403, 404, 501, 503), resp.text
    assert "hello" not in resp.text
