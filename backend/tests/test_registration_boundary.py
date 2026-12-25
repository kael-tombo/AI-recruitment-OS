"""Who a stranger can become by signing up, and what the new account can reach."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel

import main
from apps.auth_service.main import _rate_limit_auth_dep, auth_rate_limiter
from apps.sso_service.main import _find_or_create_user
from shared.core.database import get_db_dependency
from shared.core.models.identity import User
from shared.core.models.tenant import Tenant
from shared.core.security import create_access_token

PASSWORD = "Str0ng!Passw0rd-x"


@pytest_asyncio.fixture
async def app(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def db():
        async with sessions() as session:
            yield session
            await session.commit()

    async def no_limit(*_args):
        return True, 0

    monkeypatch.setattr(auth_rate_limiter, "check", no_limit)  # tested elsewhere
    main.app.dependency_overrides.update({get_db_dependency: db, _rate_limit_auth_dep: lambda: None})
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as http:
        yield SimpleNamespace(http=http, sessions=sessions)
    main.app.dependency_overrides.clear()
    await engine.dispose()


async def _register(app, email, **extra):
    body = {"email": email, "full_name": "A Person", "password": PASSWORD, **extra}
    return await app.http.post("/api/v1/auth/register", json=body)


def _bearer(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize("role", ["super_admin", "tenant_admin", "recruiter", "hiring_manager", "interviewer", "nonsense"])
async def test_a_stranger_cannot_choose_a_privileged_role(app, role):
    assert (await _register(app, "a@example.com", role=role)).status_code == 403
    async with app.sessions() as session:
        assert (await session.execute(select(User))).first() is None


async def test_each_new_account_gets_its_own_private_workspace(app):
    for email in ("a@example.com", "b@example.com"):
        response = await _register(app, email, role="candidate")
        assert response.status_code == 200, response.text
        assert response.json()["role"] == "candidate"
    async with app.sessions() as session:
        first, second = (await session.execute(select(User.tenant_id))).scalars()
        sso, _ = await _find_or_create_user(
            session, provider="google", provider_user_id="g1", email="c@example.com", full_name="C", avatar_url=None
        )
    assert len({first, second, sso.tenant_id, "default"}) == 4


async def test_the_password_rules_cannot_be_switched_off_by_the_caller(app):
    body = {"email": "a@example.com", "full_name": "A", "bypass_password_complexity": True, "password": "password"}
    assert (await app.http.post("/api/v1/auth/register", json=body)).status_code == 422


@pytest.mark.parametrize(
    ("role", "tenant", "seen"),
    [("tenant_admin", "default", ["default"]), ("candidate", "t_a", ["t_a"]), ("super_admin", "x", ["t_a", "t_b"])],
)
async def test_only_the_platform_operator_sees_every_tenant(app, role, tenant, seen):
    async with app.sessions() as session:
        session.add_all([Tenant(id=i, name=i, slug=i) for i in ("t_a", "t_b")])
        await session.commit()
    headers = _bearer(create_access_token({"sub": "u", "role": role, "tenant_id": tenant}))
    listed = (await app.http.get("/api/v1/tenants/", headers=headers)).json()
    assert sorted(t["id"] for t in listed["data"]) == seen
    other = await app.http.get("/api/v1/tenants/t_b", headers=headers)
    assert other.status_code == (200 if role == "super_admin" else 404)


async def test_tenant_usage_is_withheld_not_invented(app):
    headers = _bearer(create_access_token({"sub": "u", "role": "tenant_admin", "tenant_id": "t_a"}))
    for path in ("usage", "usage/history"):
        response = await app.http.get(f"/api/v1/tenants/t_a/{path}", headers=headers)
        assert (response.status_code, response.json()["detail"]["code"]) == (501, "capability_withheld")
