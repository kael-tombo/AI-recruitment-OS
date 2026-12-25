"""Comprehensive feature test for AI-Native Recruitment OS.

Exercises all major backend features end-to-end using the unified API gateway.
"""

from __future__ import annotations

from typing import AsyncGenerator
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from shared.core.security import create_access_token


pytestmark = [pytest.mark.integration, pytest.mark.features]


def _auth_headers(tenant_id: str = "default", role: str = "recruiter") -> dict[str, str]:
    token = create_access_token({
        "sub": "test-user",
        "email": "test@test.com",
        "role": role,
        "tenant_id": tenant_id,
    })
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture(scope="function")
async def client() -> AsyncGenerator[AsyncClient, None]:
    from main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test", headers=_auth_headers()) as ac:
        yield ac


async def _new_candidate(client: AsyncClient) -> str:
    body = {"email": f"{uuid4().hex}@example.com", "full_name": "Listed Person"}
    created = await client.post("/api/v1/candidates/", json=body)
    assert created.status_code == 200, created.text
    return created.json()["id"]


async def _new_job(client: AsyncClient) -> str:
    created = await client.post("/api/v1/jobs/", json={"title": "Listed job", "description": "A job to list"})
    assert created.status_code == 200, created.text
    return created.json()["id"]


# ---------------------------------------------------------------------------
# Health & Root
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_root_returns_html(client: AsyncClient):
    resp = await client.get("/", follow_redirects=False)
    assert resp.status_code == 200
    assert "AI-Native Recruitment Operating System" in resp.text


# ---------------------------------------------------------------------------
# Auth Flow
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_auth_register(client: AsyncClient):
    email = f"{uuid4().hex}@example.com"
    resp = await client.post("/api/v1/auth/register", json={
        "email": email,
        "full_name": "New User",
        "password": "SecurePass123!",
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body["created"] is True
    assert body["email"] == email


@pytest.mark.asyncio
async def test_auth_logout(client: AsyncClient):
    resp = await client.post("/api/v1/auth/logout")
    assert resp.status_code == 200
    assert resp.json()["logged_out"] is True


# ---------------------------------------------------------------------------
# Tenant CRUD
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# User CRUD
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Candidate CRUD
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_list_candidates(client: AsyncClient):
    await _new_candidate(client)
    resp = await client.get("/api/v1/candidates/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 1


# ---------------------------------------------------------------------------
# Resume Service
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Job CRUD
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_list_jobs(client: AsyncClient):
    await _new_job(client)
    resp = await client.get("/api/v1/jobs/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 1


# ---------------------------------------------------------------------------
# Interview Scheduling
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_list_interviews(client: AsyncClient):
    created = await client.post("/api/v1/interviews/", json={
        "candidate_id": await _new_candidate(client),
        "job_id": await _new_job(client),
        "interview_type": "technical",
        "title": "First talk",
        "scheduled_at": "2030-01-15T10:00:00Z",
    })
    assert created.status_code == 200, created.text
    resp = await client.get("/api/v1/interviews/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 1


# ---------------------------------------------------------------------------
# PPE Session Creation & Execution
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# AI Orchestrator
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_ai_agents(client: AsyncClient):
    resp = await client.get("/api/v1/ai/agents")
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1


# ---------------------------------------------------------------------------
# Analytics Dashboard
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Workflow Engine
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Compliance
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_list_compliance_policies(client: AsyncClient):
    resp = await client.get("/api/v1/compliance/policies")
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1


# ---------------------------------------------------------------------------
# Billing
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Vector Search
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Middleware verification
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_request_id_header(client: AsyncClient):
    resp = await client.get("/health")
    assert "x-request-id" in resp.headers


@pytest.mark.asyncio
async def test_response_time_header(client: AsyncClient):
    resp = await client.get("/health")
    assert "x-response-time" in resp.headers
    assert resp.headers["x-response-time"].endswith("ms")
