"""Support tickets are stored, and only the author and the operator read them."""
from __future__ import annotations

import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel

from apps.support_service.main import router
from shared.core.database import get_db_dependency
from shared.core.security import create_access_token


def auth(user_id: str, role: str = "recruiter", tenant: str = "acme") -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token({'sub': user_id, 'role': role, 'tenant_id': tenant})}"}


AUTHOR = auth("ann")
OPERATOR = auth("root", "super_admin", "platform")
OTHERS = [auth("bob"), auth("boss", "tenant_admin"), auth("ann", tenant="other")]


@pytest_asyncio.fixture
async def client():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    app = FastAPI()
    app.include_router(router)

    async def db():
        async with sessions() as session:
            yield session

    app.dependency_overrides[get_db_dependency] = db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    await engine.dispose()


async def new_ticket(client: AsyncClient, **headers) -> str:
    body = {"subject": "Cannot upload", "description": "A file is refused", "metadata": {"page": "resume"}}
    created = await client.post("/tickets", json=body, headers=AUTHOR | headers)
    assert created.status_code == 200, created.text
    return created.json()["id"]


async def test_a_conversation_is_kept_with_its_order_and_authors(client):
    path = f"/tickets/{await new_ticket(client)}"
    await client.post(f"{path}/messages", json={"body": "Which file?"}, headers=OPERATOR)
    await client.post(f"{path}/messages", json={"body": "A PDF", "is_staff": True}, headers=AUTHOR)
    ticket = (await client.get(path, headers=AUTHOR)).json()
    assert [(m["author"], m["is_staff"], m["body"]) for m in ticket["messages"]] == [
        ("ann", False, "A file is refused"),
        ("support_staff", True, "Which file?"),
        ("ann", False, "A PDF"),
    ]
    assert (ticket["status"], ticket["message_count"], ticket["metadata"]) == ("in_progress", 3, {"page": "resume"})
    assert ticket["created_at"].endswith("+00:00")


async def test_nobody_else_can_read_or_change_a_ticket(client):
    path = f"/tickets/{await new_ticket(client)}"
    for headers in OTHERS:
        assert (await client.get(path, headers=headers)).status_code == 404
        assert (await client.put(path, json={"status": "closed"}, headers=headers)).status_code == 404
        assert (await client.post(f"{path}/messages", json={"body": "x"}, headers=headers)).status_code == 404
        assert (await client.delete(path, headers=headers)).status_code == 404
        listed = await client.get("/tickets", params={"mine_only": False}, headers=headers)
        assert listed.json() == {"data": [], "total": 0}
        assert (await client.get("/stats", headers=headers)).json()["total"] == 0
    seen = await client.get("/tickets", params={"mine_only": False}, headers=OPERATOR)
    assert seen.json()["total"] == 1


async def test_the_author_comes_from_the_token_not_from_a_header(client):
    ticket = await new_ticket(client, **{"X-User-ID": "bob"})
    assert (await client.get(f"/tickets/{ticket}", headers=AUTHOR)).json()["created_by"] == "ann"


async def test_close_reopen_and_counts(client):
    path = f"/tickets/{await new_ticket(client)}"
    await new_ticket(client)
    closed = (await client.post(f"{path}/close", params={"resolution": "Fixed"}, headers=OPERATOR)).json()
    assert closed["status"] == "closed" and closed["closed_at"] and closed["message_count"] == 2
    assert (await client.get("/stats", headers=AUTHOR)).json() == {"total": 2, "by_status": {"closed": 1, "open": 1}, "open": 1}
    assert (await client.get("/tickets", params={"status": "closed"}, headers=AUTHOR)).json()["total"] == 1
    reopened = (await client.put(path, json={"status": "open"}, headers=AUTHOR)).json()
    assert (reopened["status"], reopened["closed_at"]) == ("open", None)


async def test_only_support_assigns_and_an_empty_subject_is_refused(client):
    path = f"/tickets/{await new_ticket(client)}"
    assert (await client.put(path, json={"assigned_to": "ann"}, headers=AUTHOR)).status_code == 403
    assert (await client.put(path, json={"assigned_to": "root"}, headers=OPERATOR)).json()["assigned_to"] == "root"
    assert (await client.put(path, json={"subject": ""}, headers=AUTHOR)).status_code == 422
    assert (await client.put(path, json={"subject": None}, headers=AUTHOR)).json()["subject"] == "Cannot upload"


async def test_a_deleted_ticket_is_gone(client):
    path = f"/tickets/{await new_ticket(client)}"
    assert (await client.delete(path, headers=AUTHOR)).status_code == 200
    assert (await client.get(path, headers=AUTHOR)).status_code == 404
