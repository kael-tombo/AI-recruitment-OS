"""Every way to add a member, a candidate or a job stops at the limit of the plan."""
from __future__ import annotations

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel
from strawberry.fastapi import GraphQLRouter

from apps.candidate_service.main import router as candidates
from apps.graphql_api.main import make_context_getter, schema
from apps.import_service.main import router as imports
from apps.job_service.main import router as jobs
from apps.user_service.main import router as users
from shared.core.database import get_db_dependency
from shared.core.models.candidate import Candidate
from shared.core.models.identity import User, UserRole, UserStatus
from shared.core.models.recruitment import Job
from shared.core.models.tenant import Tenant
from shared.core.security import create_access_token

# The free plan: 3 members, 50 candidates, 10 jobs.
HEADERS = {"Authorization": f"Bearer {create_access_token({'sub': 'boss', 'role': 'tenant_admin', 'tenant_id': 'acme'})}"}
CSV = "full_name,email\nNew One,n1@example.com\nNew Two,n2@example.com\n"


def person(name: str, role: UserRole = UserRole.RECRUITER, status: UserStatus = UserStatus.ACTIVE, tenant: str = "acme") -> User:
    return User(id=name, tenant_id=tenant, email=f"{name}@example.com", full_name=name, role=role, status=status, hashed_password="x")


def candidate(n: int) -> Candidate:
    return Candidate(tenant_id="acme", email=f"c{n}@example.com", full_name=f"C {n}")


def job(n: int) -> Job:
    return Job(id=f"j{n}", tenant_id="acme", title=f"Job {n}", description="A job", is_template=n == 0)


@pytest_asyncio.fixture
async def sessions():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    make = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with make() as db:
        db.add_all([person("boss", UserRole.TENANT_ADMIN), person("rita"), person("sam")])
        # None of these takes a seat in this workspace.
        db.add_all([person("gone", status=UserStatus.SUSPENDED), person("applicant", UserRole.CANDIDATE), person("other", tenant="other")])
        db.add_all([candidate(n) for n in range(50)] + [job(n) for n in range(10)])
        await db.commit()
    yield make
    await engine.dispose()


@pytest_asyncio.fixture
async def client(sessions):
    app = FastAPI()
    for prefix, router in {"/candidates": candidates, "/imports": imports, "/jobs": jobs, "/users": users}.items():
        app.include_router(router, prefix=prefix)
    app.include_router(GraphQLRouter(schema, context_getter=make_context_getter(session_factory=sessions)), prefix="/graphql")

    async def db():
        async with sessions() as session:
            yield session
            await session.commit()

    app.dependency_overrides[get_db_dependency] = db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers=HEADERS) as ac:
        yield ac


async def count(sessions, model) -> int:
    async with sessions() as db:
        return (await db.execute(select(func.count()).select_from(model).where(model.tenant_id == "acme"))).scalar_one()


async def enterprise(sessions) -> None:
    async with sessions() as db:
        db.add(Tenant(id="acme", name="Acme", slug="acme", plan="enterprise"))
        await db.commit()


REST = {
    "a member": (User, "POST", "/users/", {"email": "new@example.com", "full_name": "New"}),
    "a candidate": (Candidate, "POST", "/candidates/", {"email": "new@example.com", "full_name": "New"}),
    "a LinkedIn import": (
        Candidate, "POST", "/imports/candidates/linkedin",
        {"email": "new@example.com", "name": "New", "linkedin_url": "https://linkedin.com/in/new"},
    ),
    "a job": (Job, "POST", "/jobs/", {"title": "New job", "description": "A new job"}),
    "a cloned job": (Job, "POST", "/jobs/j1/clone", {}),
    "a job from a template": (
        Job, "POST", "/jobs/from-template/j0", {"title": "New job", "department": "Sales", "location": "Paris"},
    ),
}


@pytest.mark.parametrize("what", REST)
async def test_the_limit_stops_each_way_to_add(client, sessions, what):
    model, method, path, body = REST[what]
    before = await count(sessions, model)
    refused = await client.request(method, path, json=body)
    assert refused.status_code == 402, refused.text
    detail = refused.json()["detail"]
    assert detail["code"] == "quota_exceeded" and detail["message"].startswith("Your plan allows")
    assert await count(sessions, model) == before

    await enterprise(sessions)
    allowed = await client.request(method, path, json=body)
    assert allowed.status_code in (200, 201), allowed.text
    assert await count(sessions, model) == before + 1


GRAPHQL = {
    "createCandidate": (Candidate, 'mutation { createCandidate(input: {email: "n@example.com", fullName: "N"}) { id } }'),
    "createJob": (Job, 'mutation { createJob(input: {title: "New job", description: "A job"}) { id } }'),
}


@pytest.mark.parametrize("what", GRAPHQL)
async def test_the_limit_stops_graphql(client, sessions, what):
    model, query = GRAPHQL[what]
    before = await count(sessions, model)
    body = (await client.post("/graphql", json={"query": query})).json()
    assert body["errors"][0]["extensions"]["code"] == "quota_exceeded"
    assert await count(sessions, model) == before
    await enterprise(sessions)
    assert "errors" not in (await client.post("/graphql", json={"query": query})).json()
    assert await count(sessions, model) == before + 1


async def test_a_file_fills_the_plan_and_names_the_rows_left_out(client, sessions):
    async with sessions() as db:
        await db.delete((await db.execute(select(Candidate).limit(1))).scalar_one())
        await db.commit()
    result = (await client.post("/imports/candidates/csv", files={"file": ("c.csv", CSV, "text/csv")})).json()
    assert (result["imported"], result["failed"]) == (1, 1)
    assert (result["errors"][0]["row"], result["errors"][0]["email"]) == (2, "n2@example.com")
    assert "no room" in result["errors"][0]["error"]
    assert await count(sessions, Candidate) == 50


async def test_removing_a_member_frees_the_seat_and_giving_it_back_needs_one(client):
    assert (await client.put("/users/gone", json={"status": "active"})).status_code == 402
    assert (await client.put("/users/rita", json={"full_name": "Rita R"})).status_code == 200
    assert (await client.delete("/users/rita")).status_code == 200
    assert (await client.put("/users/gone", json={"status": "active"})).status_code == 200
    assert (await client.put("/users/rita", json={"status": "active"})).status_code == 402
