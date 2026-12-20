"""The candidate endpoints of the deployed app."""

from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from shared.core.database import get_db_dependency
from shared.core.security import create_access_token

pytestmark = [pytest.mark.integration, pytest.mark.candidates]

CANDIDATES = "/api/v1/candidates/"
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
async def test_candidate_from_creation_to_deletion(client: AsyncClient):
    person = {"email": "new.candidate@example.com", "full_name": "New Candidate"}
    created = await client.post(CANDIDATES, json=person, headers=RECRUITER)
    assert created.status_code in (200, 201), created.text
    url = CANDIDATES + created.json()["id"]

    listed = await client.get(CANDIDATES, params={"limit": 10}, headers=RECRUITER)
    assert [c["email"] for c in listed.json()["data"]] == [person["email"]]
    assert (await client.post(CANDIDATES, json=person, headers=RECRUITER)).status_code == 409

    updated = await client.put(url, json={"full_name": "Updated Name"}, headers=RECRUITER)
    assert updated.status_code == 200
    assert (await client.get(url, headers=RECRUITER)).json()["full_name"] == "Updated Name"

    assert (await client.delete(url, headers=RECRUITER)).status_code in (200, 204)
    assert (await client.get(url, headers=RECRUITER)).status_code == 404


@pytest.mark.asyncio
@pytest.mark.parametrize("body", [{}, {"email": "not-email", "full_name": "Test"}])
async def test_bad_input_is_refused(client: AsyncClient, body: dict):
    assert (await client.post(CANDIDATES, json=body, headers=RECRUITER)).status_code == 422


@pytest.mark.asyncio
async def test_unknown_candidates_are_not_found(client: AsyncClient):
    for method, path in (("GET", ""), ("DELETE", ""), ("GET", "/skills"), ("POST", "/enrich")):
        resp = await client.request(method, f"{CANDIDATES}unknown{path}", headers=RECRUITER)
        assert resp.status_code == 404, (method, path, resp.text)
