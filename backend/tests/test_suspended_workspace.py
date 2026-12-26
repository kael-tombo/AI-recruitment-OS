"""A suspended workspace loses access at once, and gets it back when the operator lifts it."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pyotp
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel

import main
from apps.auth_service.main import _rate_limit_auth_dep, auth_rate_limiter
from apps.websocket_service import main as sockets
from shared.core import database
from shared.core.database import get_db_dependency
from shared.core.models.identity import User, UserRole
from shared.core.security import create_access_token, hash_password
from shared.tenants.access import SUSPENDED

PASSWORD = "Str0ng!Passw0rd-x"
JOBS = "/api/v1/jobs/"


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def token(sub: str, role: str = "recruiter", tenant: str = "acme") -> str:
    return create_access_token({"sub": sub, "role": role, "tenant_id": tenant})


OPERATOR = bearer(token("root", "super_admin"))  # belongs to the workspace that gets suspended


@pytest_asyncio.fixture
async def app(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with sessions() as db:
        for name, tenant in (("rita", "acme"), ("sam", "other")):
            db.add(User(id=name, tenant_id=tenant, email=f"{name}@example.com", full_name=name, role=UserRole.RECRUITER, hashed_password=hash_password(PASSWORD)))
        await db.commit()

    async def db():
        async with sessions() as session:
            yield session
            await session.commit()

    async def no_limit(*_args):
        return True, 0

    monkeypatch.setattr(auth_rate_limiter, "check", no_limit)  # tested elsewhere
    monkeypatch.setattr(database, "async_session_factory", sessions)
    main.app.dependency_overrides.update({get_db_dependency: db, _rate_limit_auth_dep: lambda: None})
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as http:
        yield SimpleNamespace(http=http, sessions=sessions)
    main.app.dependency_overrides.clear()
    await engine.dispose()


async def set_status(app, status: str) -> None:
    changed = await app.http.put("/api/v1/tenants/acme", json={"status": status}, headers=OPERATOR)
    assert changed.status_code == 200, changed.text


async def login(app, name: str = "rita"):
    return await app.http.post("/api/v1/auth/login", json={"email": f"{name}@example.com", "password": PASSWORD})


@pytest.mark.parametrize("status", ["suspended", "deleted"])
async def test_a_person_already_signed_in_is_refused_until_the_suspension_is_lifted(app, status):
    session = bearer((await login(app)).json()["access_token"])
    assert (await app.http.get(JOBS, headers=session)).status_code == 200
    await set_status(app, status)
    for method, path in (("GET", JOBS), ("GET", "/api/v1/tenants/current"), ("POST", "/graphql/graphql")):
        refused = await app.http.request(method, path, headers=session)
        assert (refused.status_code, refused.json()["detail"]) == (403, SUSPENDED), path
    await set_status(app, "active")
    assert (await app.http.get(JOBS, headers=session)).status_code == 200


async def test_other_workspaces_and_the_operator_keep_their_access(app):
    await set_status(app, "suspended")
    assert (await app.http.get(JOBS, headers=bearer(token("sam", tenant="other")))).status_code == 200
    assert (await app.http.get(JOBS, headers=OPERATOR)).status_code == 200
    assert (await login(app, "sam")).status_code == 200


async def test_nobody_signs_in_or_renews_and_signing_out_still_works(app):
    session = (await login(app)).json()
    await set_status(app, "suspended")
    refused = await login(app)
    assert (refused.status_code, refused.json()["detail"]) == (403, SUSPENDED)
    for path in ("refresh", "refresh-rotation"):
        renewed = await app.http.post(f"/api/v1/auth/{path}", json={"refresh_token": session["refresh_token"]})
        assert renewed.status_code == 401, f"{path}: {renewed.text}"
    assert (await app.http.post("/api/v1/auth/logout", headers=bearer(session["access_token"]))).status_code == 200


async def test_a_wrong_password_does_not_reveal_the_suspension(app):
    await set_status(app, "suspended")
    wrong = await app.http.post("/api/v1/auth/login", json={"email": "rita@example.com", "password": "Wrong!Passw0rd-x"})
    assert wrong.status_code == 401 and "suspended" not in wrong.text


async def test_a_sign_in_code_does_not_go_around_the_suspension(app):
    secret = pyotp.random_base32()
    async with app.sessions() as db:
        user = await db.get(User, "rita")
        user.totp_enabled, user.totp_secret = True, secret
        await db.commit()
    pending = (await login(app)).json()["pending_token"]
    await set_status(app, "suspended")
    body = {"pending_token": pending, "code": pyotp.TOTP(secret).now()}
    assert (await app.http.post("/api/v1/auth/login/2fa", json=body)).status_code == 403


async def test_a_socket_is_refused(app):
    class Socket:
        closed = None

        async def accept(self): ...

        async def receive_json(self):
            return {"action": "auth", "token": token("rita")}

        async def close(self, code, reason):
            self.closed = code

    assert (await sockets._sign_in(Socket()))["sub"] == "rita"
    await set_status(app, "suspended")
    socket = Socket()
    assert await sockets._sign_in(socket) is None
    assert socket.closed == 1008


async def test_nobody_gets_in_when_the_status_cannot_be_read(app, monkeypatch):
    def broken():
        raise OperationalError("select", {}, Exception("database is down"))

    monkeypatch.setattr(database, "async_session_factory", broken)
    answer = await app.http.get(JOBS, headers=bearer(token("rita")))
    assert answer.status_code == 503 and "database is down" not in answer.text


@pytest.mark.parametrize("last", [True, OSError("database is down")])
async def test_an_open_socket_is_closed_soon_after(monkeypatch, last):
    answers = [False, False, last]  # the status changes while the socket is open
    closed = []

    async def status_now(_claims):
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    class Socket:
        async def close(self, code, reason):
            closed.append((code, len(answers)))

    monkeypatch.setattr(sockets, "STATUS_CHECK_SECONDS", 0)
    monkeypatch.setattr(sockets, "claims_suspended", status_now)
    await asyncio.wait_for(sockets._close_when_suspended(Socket(), {"tenant_id": "acme", "role": "recruiter"}), 5)
    assert closed == [(1008, 0)]
