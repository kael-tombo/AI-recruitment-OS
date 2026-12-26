"""A visitor can leave a message; only the operator can read or erase it."""
from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel

import main
from apps.contact_service.main import _limiter
from shared.core.database import get_db_dependency
from shared.core.security import create_access_token
from shared.middleware.rate_limit import _InMemoryBackend

URL = "/api/v1/contact"
BODY = {"name": "A Person", "email": "a@example.com", "intent": "pilot", "message": "We hire two engineers."}


def _auth(role):
    return {"Authorization": "Bearer " + create_access_token({"sub": "u", "role": role, "tenant_id": "t"})}


@pytest_asyncio.fixture
async def http(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def db():
        async with sessions() as session:
            yield session

    main.app.dependency_overrides[get_db_dependency] = db
    monkeypatch.setattr(_limiter, "_backend", _InMemoryBackend())
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
        yield client
    main.app.dependency_overrides.clear()
    await engine.dispose()


async def test_a_visitor_leaves_a_message_and_only_the_operator_reads_and_erases_it(http):
    created = await http.post(URL, json=BODY)
    assert created.status_code == 201, created.text
    assert (await http.get(URL)).status_code == 401
    for role in ("candidate", "recruiter", "tenant_admin"):
        assert (await http.get(URL, headers=_auth(role))).status_code == 403
    operator = _auth("super_admin")
    listed = (await http.get(URL, headers=operator)).json()
    assert [m["message"] for m in listed] == [BODY["message"]]
    assert (await http.delete(f"{URL}/{listed[0]['id']}", headers=operator)).status_code == 204
    assert (await http.get(URL, headers=operator)).json() == []


@pytest.mark.parametrize("change", [{"email": "no"}, {"message": "short"}, {"intent": "x"}, {"role": "admin"}, {"message": "x" * 4001}])
async def test_a_bad_message_is_refused(http, change):
    assert (await http.post(URL, json=BODY | change)).status_code == 422


async def test_one_address_cannot_flood_the_inbox(http):
    codes = [(await http.post(URL, json=BODY)).status_code for _ in range(4)]
    assert codes == [201, 201, 201, 429]
