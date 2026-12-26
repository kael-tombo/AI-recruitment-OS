"""Workspace members are real accounts: they sign in, and losing access means losing it."""
from __future__ import annotations

import os
import sys

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from apps.auth_service.main import router as auth_router
from apps.user_service.main import router as users_router
from shared.core.database import get_db_dependency
from shared.core.models.compliance import AuditEntry
from shared.core.models.identity import User, UserRole, UserStatus
from shared.core.security import create_access_token, hash_password


def person(user_id: str, role: UserRole, tenant: str = "acme") -> User:
    return User(id=user_id, tenant_id=tenant, email=f"{user_id}@example.com", full_name=user_id, role=role, hashed_password=hash_password("Old-Passw0rd"))


def auth(user_id: str, role: str, tenant: str = "acme") -> dict[str, str]:
    token = create_access_token({"sub": user_id, "email": f"{user_id}@example.com", "role": role, "tenant_id": tenant})
    return {"Authorization": f"Bearer {token}"}


ADMIN = auth("boss", "tenant_admin")


@pytest_asyncio.fixture
async def factory():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    make = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with make() as db:
        db.add_all(
            [
                person("boss", UserRole.TENANT_ADMIN),
                person("operator", UserRole.SUPER_ADMIN),
                person("applicant", UserRole.CANDIDATE),
                person("outsider", UserRole.RECRUITER, "other"),
            ]
        )
        await db.commit()
    yield make
    await engine.dispose()


@pytest_asyncio.fixture
async def client(factory):
    app = FastAPI()
    app.include_router(auth_router, prefix="/auth")
    app.include_router(users_router, prefix="/users")

    async def db():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db_dependency] = db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


async def add(client, email="new@example.com", role="recruiter"):
    response = await client.post("/users/", json={"email": email, "full_name": "New Person", "role": role}, headers=ADMIN)
    assert response.status_code == 200, response.text
    return response.json()


async def sign_in(client, email, password):
    return await client.post("/auth/login", json={"email": email, "password": password})


@pytest.mark.asyncio
async def test_an_added_member_signs_in_with_the_first_password(client):
    member = await add(client, "New@Example.com")
    response = await sign_in(client, "new@example.com", member["temporary_password"])
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "recruiter"

    listed = (await client.get("/users/", headers=ADMIN)).json()
    assert {m["id"] for m in listed["data"]} == {"boss", "operator", member["id"]}
    assert "password" not in str(listed)


@pytest.mark.asyncio
async def test_a_workspace_cannot_create_an_operator_or_reuse_an_email(client):
    for role in ("super_admin", "candidate", "admin"):
        body = {"email": "x@example.com", "full_name": "X", "role": role}
        assert (await client.post("/users/", json=body, headers=ADMIN)).status_code == 422
    body = {"email": "outsider@example.com", "full_name": "X", "role": "recruiter"}
    assert (await client.post("/users/", json=body, headers=ADMIN)).status_code == 409


@pytest.mark.asyncio
async def test_removed_access_cannot_be_taken_back_by_the_person(client):
    member = await add(client)
    password = member["temporary_password"]
    session = (await sign_in(client, "new@example.com", password)).json()

    removed = await client.delete(f"/users/{member['id']}", headers=ADMIN)
    assert removed.json()["status"] == "suspended"

    credentials = {"email": "new@example.com", "password": password}
    assert (await sign_in(client, **credentials)).status_code == 403
    assert (await client.post("/auth/refresh", json={"refresh_token": session["refresh_token"]})).status_code == 401
    assert (await client.post("/auth/reactivate", json=credentials)).status_code == 403

    assert (await client.put(f"/users/{member['id']}", json={"status": "active"}, headers=ADMIN)).status_code == 200
    assert (await sign_in(client, **credentials)).status_code == 200


@pytest.mark.asyncio
async def test_an_admin_cannot_lock_themselves_out_or_touch_an_operator(client):
    for change in ({"role": "recruiter"}, {"status": "suspended"}):
        assert (await client.put("/users/boss", json=change, headers=ADMIN)).status_code == 409
        assert (await client.put("/users/operator", json=change, headers=ADMIN)).status_code == 403
    assert (await client.post("/users/operator/password", headers=ADMIN)).status_code == 403


@pytest.mark.asyncio
async def test_strangers_and_candidates_are_not_members(client):
    for user_id in ("outsider", "applicant"):
        assert (await client.get(f"/users/{user_id}", headers=ADMIN)).status_code == 404
        assert (await client.post(f"/users/{user_id}/password", headers=ADMIN)).status_code == 404


@pytest.mark.asyncio
async def test_an_old_token_does_not_keep_admin_rights(client, factory):
    async with factory() as db:
        (await db.get(User, "boss")).role = UserRole.RECRUITER
        await db.commit()
    body = {"email": "x@example.com", "full_name": "X", "role": "recruiter"}
    assert (await client.post("/users/", json=body, headers=ADMIN)).status_code == 403


@pytest.mark.asyncio
async def test_a_new_password_replaces_the_old_one_and_is_logged_without_it(client, factory):
    member = await add(client)
    fresh = (await client.post(f"/users/{member['id']}/password", headers=ADMIN)).json()["temporary_password"]
    assert (await sign_in(client, "new@example.com", member["temporary_password"])).status_code == 401
    assert (await sign_in(client, "new@example.com", fresh)).status_code == 200
    async with factory() as db:
        rows = (await db.execute(select(AuditEntry).where(AuditEntry.actor_id == "boss"))).scalars().all()
    assert [row.action for row in rows] == ["user.member_added", "user.password_reset"]
    assert all(fresh not in row.details and member["temporary_password"] not in row.details for row in rows)


@pytest.mark.asyncio
async def test_someone_who_closed_their_account_decides_to_come_back(client, factory):
    member = await add(client)
    async with factory() as db:
        (await db.get(User, member["id"])).status = UserStatus.INACTIVE
        await db.commit()
    assert (await client.put(f"/users/{member['id']}", json={"status": "active"}, headers=ADMIN)).status_code == 409
