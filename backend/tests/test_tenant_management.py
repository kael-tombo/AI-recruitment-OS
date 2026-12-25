"""Tests for tenant management — current tenant, usage, limits, quotas, billing.

Covers:

* ``GET /api/v1/tenants/current`` — get the caller's tenant record
* ``PUT /api/v1/tenants/current`` — admin-only update path
* ``GET /api/v1/tenants/current/usage`` — live resource counts
* ``GET /api/v1/tenants/current/limits`` — plan limits + usage + remaining
* ``TenantManager`` direct unit tests (no DB)
* Quota enforcement in the candidate service
* Cross-tenant isolation
* Auth gating
"""
from __future__ import annotations

import os
import sys
import uuid
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


# ── Imports under test ────────────────────────────────────────────────────────


from shared.core.config import Settings
from shared.core.database import get_db_dependency
from shared.core.models.compliance import AuditEntry
from shared.core.models.candidate import Candidate, CandidateStatus
from shared.core.models.identity import User, UserRole, UserStatus
from shared.core.models.recruitment import Job, JobStatus
from shared.core.models.tenant import Tenant
from shared.core.security import create_access_token, hash_password
from shared.tenants import QuotaExceededError, TenantManager


# ── Test helpers ──────────────────────────────────────────────────────────────


def _token(tenant_id: str, sub: str = "user", role: str = "recruiter") -> str:
    return create_access_token({
        "sub": sub,
        "email": f"{sub}@{tenant_id}.test",
        "role": role,
        "tenant_id": tenant_id,
    })


def _auth(tenant_id: str, sub: str = "user", role: str = "recruiter") -> dict[str, str]:
    return {"Authorization": f"Bearer {_token(tenant_id, sub, role)}"}


# ── Engine / DB fixtures ─────────────────────────────────────────────────────


@pytest_asyncio.fixture
async def engine():
    eng = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with eng.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    yield eng
    async with eng.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)
    await eng.dispose()


@pytest_asyncio.fixture
async def db_override(engine):
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    def _install(app: FastAPI) -> None:
        async def _override():
            async with factory() as s:
                try:
                    yield s
                    await s.commit()
                except Exception:
                    await s.rollback()
                    raise

        app.dependency_overrides[get_db_dependency] = _override
        app.dependency_overrides[Settings] = lambda: Settings(
            SECRET_KEY="test-secret-key-that-is-at-least-32-chars-long!!",
            ENCRYPTION_KEY="test-encryption-key-that-is-at-least-32-chars!!",
            DATABASE_URL="sqlite+aiosqlite:///:memory:",
            DEBUG=False,
        )

    return _install


# ── App factories ────────────────────────────────────────────────────────────


def _build_tenants_app(install_db) -> FastAPI:
    from apps.tenant_service.main import router

    app = FastAPI()
    app.include_router(router, prefix="/api/v1/tenants")  # as in main.py
    install_db(app)
    return app


def _build_candidates_app(install_db) -> FastAPI:
    from apps.candidate_service.main import router

    app = FastAPI()
    app.include_router(router, prefix="")
    install_db(app)
    return app


# ── Clients ──────────────────────────────────────────────────────────────────


@pytest_asyncio.fixture
async def tenants_client(db_override) -> AsyncGenerator[AsyncClient, None]:
    app = _build_tenants_app(db_override)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def candidates_client(db_override) -> AsyncGenerator[AsyncClient, None]:
    app = _build_candidates_app(db_override)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ── DB seeding helpers ───────────────────────────────────────────────────────


async def _seed_user(db: AsyncSession, tenant_id: str, email: str | None = None) -> User:
    user = User(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        email=email or f"{uuid.uuid4().hex[:8]}@example.com",
        full_name="Seed User",
        hashed_password=hash_password("TestPassword123!"),
        role=UserRole.RECRUITER,
        status=UserStatus.ACTIVE,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def _seed_candidate(db: AsyncSession, tenant_id: str, email: str | None = None) -> Candidate:
    candidate = Candidate(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        email=email or f"cand_{uuid.uuid4().hex[:8]}@example.com",
        full_name="Seed Candidate",
        status=CandidateStatus.NEW,
    )
    db.add(candidate)
    await db.commit()
    await db.refresh(candidate)
    return candidate


async def _seed_job(db: AsyncSession, tenant_id: str, title: str | None = None) -> Job:
    job = Job(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        title=title or f"Job {uuid.uuid4().hex[:6]}",
        description="Seeded job",
        status=JobStatus.OPEN,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    return job


async def _set_plan(engine, tenant_id: str, plan: str) -> None:
    async with async_sessionmaker(engine, class_=AsyncSession)() as db:
        db.add(Tenant(id=tenant_id, name=tenant_id, slug=tenant_id, plan=plan))
        await db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/v1/tenants/current
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_current_tenant_auto_creates(tenants_client: AsyncClient):
    r = await tenants_client.get(
        "/api/v1/tenants/current", headers=_auth("tenant-A", "alice")
    )
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == "tenant-A"
    assert body["plan"] == "free"
    assert body["status"] == "active"
    assert body["name"] == "tenant-A"


@pytest.mark.asyncio
async def test_get_current_tenant_requires_auth(tenants_client: AsyncClient):
    r = await tenants_client.get("/api/v1/tenants/current")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_get_current_tenant_isolated_per_tenant(tenants_client: AsyncClient):
    r1 = await tenants_client.get(
        "/api/v1/tenants/current", headers=_auth("tenant-A", "alice", "tenant_admin")
    )
    r2 = await tenants_client.get(
        "/api/v1/tenants/current", headers=_auth("tenant-B", "bob", "tenant_admin")
    )
    assert r1.json()["id"] == "tenant-A"
    assert r2.json()["id"] == "tenant-B"
    assert r1.json()["id"] != r2.json()["id"]


# ─────────────────────────────────────────────────────────────────────────────
# PUT /api/v1/tenants/current
# ─────────────────────────────────────────────────────────────────────────────


OPERATOR = _auth("platform", "root", "super_admin")


@pytest.mark.asyncio
async def test_an_admin_renames_the_workspace_and_the_name_is_stored(tenants_client: AsyncClient):
    admin = _auth("tenant-A", "adminA", "tenant_admin")
    r = await tenants_client.put("/api/v1/tenants/current", json={"name": "Acme Inc"}, headers=admin)
    assert r.status_code == 200
    # Another request has another database session: nothing is kept in the process.
    for path in ("current", "tenant-A"):
        assert (await tenants_client.get(f"/api/v1/tenants/{path}", headers=admin)).json()["name"] == "Acme Inc"


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["current", "tenant-A"])
@pytest.mark.parametrize("change", [{"plan": "enterprise"}, {"status": "suspended"}, {"name": "X", "plan": "pro"}])
async def test_a_customer_cannot_change_its_own_plan_or_status(tenants_client: AsyncClient, path, change):
    admin = _auth("tenant-A", "adminA", "tenant_admin")
    assert (await tenants_client.put(f"/api/v1/tenants/{path}", json=change, headers=admin)).status_code == 403
    after = (await tenants_client.get("/api/v1/tenants/current", headers=admin)).json()
    assert (after["name"], after["plan"], after["status"]) == ("tenant-A", "free", "active")


@pytest.mark.asyncio
async def test_the_operator_sets_the_plan_of_a_workspace_older_than_the_table(tenants_client: AsyncClient, engine):
    assert (await tenants_client.put("/api/v1/tenants/tenant-A", json={"plan": "pro"}, headers=OPERATOR)).status_code == 404
    async with async_sessionmaker(engine, class_=AsyncSession)() as db:
        await _seed_user(db, "tenant-A")
    assert (await tenants_client.put("/api/v1/tenants/tenant-A", json={"plan": "pro"}, headers=OPERATOR)).status_code == 200
    limits = (await tenants_client.get("/api/v1/tenants/current/limits", headers=_auth("tenant-A"))).json()
    assert (limits["plan_id"], limits["limits"]["candidates"]) == ("pro", 10000)


@pytest.mark.asyncio
async def test_only_the_operator_deletes_a_workspace_and_only_when_it_is_empty(tenants_client: AsyncClient, engine):
    async with async_sessionmaker(engine, class_=AsyncSession)() as db:
        await _seed_user(db, "tenant-A")
    await _set_plan(engine, "tenant-A", "pro")
    await _set_plan(engine, "tenant-B", "pro")
    admin = _auth("tenant-B", "adminB", "tenant_admin")
    assert (await tenants_client.delete("/api/v1/tenants/tenant-B", headers=admin)).status_code == 403
    assert (await tenants_client.delete("/api/v1/tenants/tenant-A", headers=OPERATOR)).status_code == 409
    assert (await tenants_client.delete("/api/v1/tenants/tenant-B", headers=OPERATOR)).status_code == 200
    assert (await tenants_client.get("/api/v1/tenants/tenant-B", headers=OPERATOR)).status_code == 404


@pytest.mark.asyncio
async def test_two_workspaces_cannot_share_an_identifier(tenants_client: AsyncClient):
    body = {"name": "Acme", "slug": "acme"}
    assert (await tenants_client.post("/api/v1/tenants/", json=body, headers=OPERATOR)).status_code == 200
    assert (await tenants_client.post("/api/v1/tenants/", json=body, headers=OPERATOR)).status_code == 409
    assert (await tenants_client.post("/api/v1/tenants/", json={**body, "slug": "b", "plan": "bogus"}, headers=OPERATOR)).status_code == 400


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["settings", "branding"])
async def test_switches_that_nothing_reads_are_withheld(tenants_client: AsyncClient, path):
    admin = _auth("tenant-A", "adminA", "tenant_admin")
    assert (await tenants_client.get(f"/api/v1/tenants/tenant-A/{path}", headers=admin)).status_code == 501
    assert (await tenants_client.put(f"/api/v1/tenants/tenant-A/{path}", json={"ai_enabled": False}, headers=admin)).status_code == 501
    assert (await tenants_client.get(f"/api/v1/tenants/tenant-B/{path}", headers=admin)).status_code == 404


@pytest.mark.asyncio
async def test_update_current_tenant_rejects_non_admin(tenants_client: AsyncClient):
    r = await tenants_client.put(
        "/api/v1/tenants/current",
        json={"name": "Hacked"},
        headers=_auth("tenant-A", "alice", "recruiter"),
    )
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_update_current_tenant_rejects_unknown_plan(tenants_client: AsyncClient):
    r = await tenants_client.put(
        "/api/v1/tenants/current",
        json={"plan": "bogus"},
        headers=OPERATOR,
    )
    assert r.status_code == 400
    assert "Unknown plan" in r.json()["detail"]


@pytest.mark.asyncio
async def test_update_current_tenant_rejects_invalid_status(tenants_client: AsyncClient):
    r = await tenants_client.put(
        "/api/v1/tenants/current",
        json={"status": "wat"},
        headers=OPERATOR,
    )
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_update_current_tenant_requires_auth(tenants_client: AsyncClient):
    r = await tenants_client.put(
        "/api/v1/tenants/current", json={"name": "Anonymous"}
    )
    assert r.status_code == 401


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/v1/tenants/current/usage
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_current_usage_zeros(tenants_client: AsyncClient):
    r = await tenants_client.get(
        "/api/v1/tenants/current/usage", headers=_auth("tenant-A", "alice")
    )
    assert r.status_code == 200
    body = r.json()
    assert body["users"] == 0
    assert body["candidates"] == 0
    assert body["jobs"] == 0
    assert body["tenant_id"] == "tenant-A"


@pytest.mark.asyncio
async def test_get_current_usage_counts_db_rows(
    tenants_client: AsyncClient, engine
):
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as db:
        await _seed_user(db, "tenant-A", email="u1@a.com")
        await _seed_user(db, "tenant-A", email="u2@a.com")
        await _seed_user(db, "tenant-A", email="u3@a.com")
        await _seed_candidate(db, "tenant-A")
        await _seed_candidate(db, "tenant-A")
        await _seed_job(db, "tenant-A")

    r = await tenants_client.get(
        "/api/v1/tenants/current/usage", headers=_auth("tenant-A", "alice")
    )
    body = r.json()
    assert body["users"] == 3
    assert body["candidates"] == 2
    assert body["jobs"] == 1


@pytest.mark.asyncio
async def test_get_current_usage_isolated_per_tenant(
    tenants_client: AsyncClient, engine
):
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as db:
        await _seed_user(db, "tenant-A")
        await _seed_user(db, "tenant-A")
        await _seed_user(db, "tenant-B")

    r_a = await tenants_client.get(
        "/api/v1/tenants/current/usage", headers=_auth("tenant-A", "alice")
    )
    r_b = await tenants_client.get(
        "/api/v1/tenants/current/usage", headers=_auth("tenant-B", "bob")
    )
    assert r_a.json()["users"] == 2
    assert r_b.json()["users"] == 1


@pytest.mark.asyncio
async def test_get_current_usage_requires_auth(tenants_client: AsyncClient):
    r = await tenants_client.get("/api/v1/tenants/current/usage")
    assert r.status_code == 401


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/v1/tenants/current/limits
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_current_limits_for_free_plan(tenants_client: AsyncClient):
    r = await tenants_client.get(
        "/api/v1/tenants/current/limits", headers=_auth("tenant-A", "alice")
    )
    assert r.status_code == 200
    body = r.json()
    assert body["plan_id"] == "free"
    assert body["limits"] == {"users": 3, "candidates": 50, "jobs": 10}


@pytest.mark.asyncio
async def test_get_current_limits_remaining(tenants_client: AsyncClient, engine):
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as db:
        await _seed_user(db, "tenant-A", email="u1@a.com")
        await _seed_candidate(db, "tenant-A")

    r = await tenants_client.get(
        "/api/v1/tenants/current/limits", headers=_auth("tenant-A", "alice")
    )
    body = r.json()
    assert body["remaining"]["users"] == 2  # 3 - 1
    assert body["remaining"]["candidates"] == 49  # 50 - 1


@pytest.mark.asyncio
async def test_get_current_limits_enterprise_unlimited(tenants_client: AsyncClient, engine):
    await _set_plan(engine, "tenant-A", "enterprise")
    body = (await tenants_client.get("/api/v1/tenants/current/limits", headers=_auth("tenant-A", "alice"))).json()
    assert body["plan_id"] == "enterprise"
    assert (body["limits"]["candidates"], body["remaining"]["candidates"]) == (-1, -1)


# ─────────────────────────────────────────────────────────────────────────────
# TenantManager
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_check_quota_counts_the_rows_of_the_tenant(engine):
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as db:
        await TenantManager(db).check_quota("t-1", "candidates")
        for i in range(50):
            await _seed_candidate(db, "t-1", email=f"c{i}@a.com")
        with pytest.raises(QuotaExceededError) as exc_info:
            await TenantManager(db).check_quota("t-1", "candidates")
        await TenantManager(db).check_quota("t-2", "candidates")
        with pytest.raises(ValueError):
            await TenantManager(db).check_quota("t-1", "spaceships")
    assert (exc_info.value.resource, exc_info.value.used, exc_info.value.limit) == ("candidates", 50, 50)


# ─────────────────────────────────────────────────────────────────────────────
# Quota enforcement in the candidate service
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_candidate_create_enforced_by_quota(candidates_client: AsyncClient, engine):
    # Free plan allows 50 candidates.  Seed 50 then attempt to create the
    # 51st — the candidate service must refuse with 402.
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as db:
        for i in range(50):
            await _seed_candidate(db, "tenant-A", email=f"c{i}@a.com")

    r = await candidates_client.post(
        "/",
        json={"email": "new@a.com", "full_name": "Over Quota"},
        headers=_auth("tenant-A", "alice", "recruiter"),
    )
    assert r.status_code == 402
    detail = r.json()["detail"]
    assert detail["code"] == "quota_exceeded"
    assert detail["resource"] == "candidates"
    assert detail["limit"] == 50
    assert detail["used"] >= 50


@pytest.mark.asyncio
async def test_candidate_create_succeeds_under_quota(candidates_client: AsyncClient):
    r = await candidates_client.post(
        "/",
        json={"email": "ok@a.com", "full_name": "Under Quota"},
        headers=_auth("tenant-A", "alice", "recruiter"),
    )
    assert r.status_code == 200
    assert r.json()["created"] is True


@pytest.mark.asyncio
async def test_candidate_create_unlimited_enterprise(
    candidates_client: AsyncClient, engine
):
    await _set_plan(engine, "tenant-A", "enterprise")
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as db:
        for i in range(60):
            await _seed_candidate(db, "tenant-A", email=f"seed{i}@a.com")

    r = await candidates_client.post(
        "/",
        json={"email": "new60@a.com", "full_name": "Enterprise Test"},
        headers=_auth("tenant-A", "alice", "recruiter"),
    )
    assert r.status_code == 200


# ─────────────────────────────────────────────────────────────────────────────
# Tenant isolation
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_tenant_isolation_usage(tenants_client: AsyncClient, engine):
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as db:
        for i in range(5):
            await _seed_user(db, "tenant-A", email=f"a{i}@a.com")
        for i in range(3):
            await _seed_user(db, "tenant-B", email=f"b{i}@b.com")

    r_a = await tenants_client.get(
        "/api/v1/tenants/current/usage", headers=_auth("tenant-A", "alice")
    )
    r_b = await tenants_client.get(
        "/api/v1/tenants/current/usage", headers=_auth("tenant-B", "bob")
    )
    assert r_a.json()["users"] == 5
    assert r_b.json()["users"] == 3
    assert r_a.json()["users"] != r_b.json()["users"]


@pytest.mark.asyncio
async def test_tenant_isolation_update_forbidden(tenants_client: AsyncClient):
    # Tenant A's admin should only see their own record (no cross-tenant
    # update via the path-parameterized /tenants/{id} route is exposed
    # in this test, but the current-tenant endpoint must still scope
    # writes to the caller's own tenant).
    r = await tenants_client.put(
        "/api/v1/tenants/current",
        json={"name": "Tenant A Inc"},
        headers=_auth("tenant-A", "adminA", "tenant_admin"),
    )
    assert r.status_code == 200
    r2 = await tenants_client.get(
        "/api/v1/tenants/current", headers=_auth("tenant-B", "adminB", "tenant_admin")
    )
    assert r2.json()["name"] != "Tenant A Inc"
    assert r2.json()["id"] == "tenant-B"


# ─────────────────────────────────────────────────────────────────────────────
# Auth gating for the new endpoints
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_unauthenticated_blocked_on_all_current_endpoints(
    tenants_client: AsyncClient,
):
    for path in (
        "/api/v1/tenants/current",
        "/api/v1/tenants/current/usage",
        "/api/v1/tenants/current/limits",
    ):
        r = await tenants_client.get(path)
        assert r.status_code == 401, f"{path} should require auth"


@pytest.mark.asyncio
async def test_the_operator_lists_customers_and_not_people_who_signed_up_alone(tenants_client: AsyncClient, engine):
    async with async_sessionmaker(engine, class_=AsyncSession)() as db:
        for uid, tenant, role, state in (
            ("a", "older", UserRole.TENANT_ADMIN, UserStatus.ACTIVE),
            ("b", "older", UserRole.RECRUITER, UserStatus.ACTIVE),
            ("c", "older", UserRole.RECRUITER, UserStatus.SUSPENDED),
            ("d", "person_1", UserRole.CANDIDATE, UserStatus.ACTIVE),
        ):
            db.add(User(id=uid, tenant_id=tenant, email=f"{uid}@example.com", full_name=uid, role=role, status=state, hashed_password="x"))
        await db.commit()
    await _set_plan(engine, "stored", "pro")
    rows = (await tenants_client.get("/api/v1/tenants/", headers=OPERATOR)).json()["data"]
    assert [(r["id"], r["plan"], r["members"], r["admin_email"]) for r in rows] == [("older", "free", 2, "a@example.com"), ("stored", "pro", 0, None)]
    own = (await tenants_client.get("/api/v1/tenants/", headers=_auth("older", "a", "tenant_admin"))).json()["data"]
    assert [r["id"] for r in own] == ["older"] and "admin_email" not in own[0]


@pytest.mark.asyncio
async def test_what_the_operator_changes_is_in_the_activity_log(tenants_client: AsyncClient, engine):
    await _set_plan(engine, "tenant-A", "free")
    for change in ({"plan": "pro"}, {"plan": "pro"}, {"status": "suspended"}, {"status": "active"}, {"name": "Acme"}):
        assert (await tenants_client.put("/api/v1/tenants/tenant-A", json=change, headers=OPERATOR)).status_code == 200
    async with async_sessionmaker(engine, class_=AsyncSession)() as db:
        entries = (await db.execute(select(AuditEntry).order_by(AuditEntry.created_at))).scalars().all()
    assert [e.action for e in entries] == ["tenant.plan_changed", "tenant.suspended", "tenant.restored"]
    assert {(e.tenant_id, e.resource_id, e.actor_id) for e in entries} == {("platform", "tenant-A", "root")}
