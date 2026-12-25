"""Comprehensive backend endpoint tests for AI-ROS.

Tests every microservice router endpoint against the unified API gateway.
Uses httpx AsyncClient with ASGI transport (no real server needed).
"""
from __future__ import annotations

import sys
import os
import pytest
import pytest_asyncio

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from httpx import ASGITransport, AsyncClient
from unittest.mock import AsyncMock, patch, MagicMock

from shared.core.security import create_access_token


def _auth_headers(tenant_id: str = "default", role: str = "recruiter") -> dict[str, str]:
    token = create_access_token({
        "sub": "test-user",
        "email": "test@test.com",
        "role": role,
        "tenant_id": tenant_id,
    })
    return {"Authorization": f"Bearer {token}"}


def _make_mock_session():
    session = AsyncMock()
    session.execute = AsyncMock()
    session.flush = AsyncMock()
    session.refresh = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.delete = AsyncMock()
    session.add = MagicMock()
    return session


@pytest_asyncio.fixture(scope="module")
async def client():
    from main import app
    from shared.core.database import get_db_dependency

    mock_session = _make_mock_session()

    async def override_db():
        yield mock_session

    app.dependency_overrides[get_db_dependency] = override_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver", headers=_auth_headers()) as ac:
        yield ac


# ============================================================================
# 1. Health Checks
# ============================================================================

class TestHealthEndpoints:
    @pytest.mark.asyncio
    async def test_root_health(self, client: AsyncClient):
        r = await client.get("/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] in ("healthy", "degraded")
        assert body["service"] == "unified-api"
        assert "checks" in body

    @pytest.mark.asyncio
    async def test_root(self, client: AsyncClient):
        r = await client.get("/", follow_redirects=True)
        assert r.status_code == 200

    @pytest.mark.asyncio
    async def test_auth_health(self, client: AsyncClient):
        r = await client.get("/api/v1/auth/health")
        assert r.status_code == 200
        assert r.json()["service"] == "auth"

    @pytest.mark.asyncio
    async def test_candidate_health(self, client: AsyncClient):
        r = await client.get("/api/v1/candidates/health")
        assert r.status_code == 200
        assert r.json()["service"] == "candidate"

    @pytest.mark.asyncio
    async def test_job_health(self, client: AsyncClient):
        r = await client.get("/api/v1/jobs/health")
        assert r.status_code == 200
        assert r.json()["service"] == "job"

    @pytest.mark.asyncio
    async def test_interview_health(self, client: AsyncClient):
        r = await client.get("/api/v1/interviews/health")
        assert r.status_code == 200
        assert r.json()["service"] == "interview"

    @pytest.mark.asyncio
    async def test_ppe_health(self, client: AsyncClient):
        r = await client.get("/api/v1/ppe/health")
        assert r.status_code == 200
        assert r.json()["service"] == "ppe"

    @pytest.mark.asyncio
    async def test_ai_health(self, client: AsyncClient):
        r = await client.get("/api/v1/ai/health")
        assert r.status_code == 200
        assert r.json()["service"] == "ai-orchestrator"

    @pytest.mark.asyncio
    async def test_analytics_health(self, client: AsyncClient):
        r = await client.get("/api/v1/analytics/health")
        assert r.status_code == 200
        assert r.json()["service"] == "analytics"

    @pytest.mark.asyncio
    async def test_workflow_health(self, client: AsyncClient):
        r = await client.get("/api/v1/workflows/health")
        assert r.status_code == 200
        assert r.json()["service"] == "workflow-engine"

    @pytest.mark.asyncio
    async def test_notification_health(self, client: AsyncClient):
        r = await client.get("/api/v1/notifications/health")
        assert r.status_code == 200
        assert r.json()["service"] == "notification"

    @pytest.mark.asyncio
    async def test_sso_health(self, client: AsyncClient):
        r = await client.get("/api/v1/sso/health")
        assert r.status_code == 200
        assert r.json()["service"] == "sso"

    @pytest.mark.asyncio
    async def test_compliance_health(self, client: AsyncClient):
        r = await client.get("/api/v1/compliance/health")
        assert r.status_code == 200
        assert r.json()["service"] == "compliance"

    @pytest.mark.asyncio
    async def test_billing_health(self, client: AsyncClient):
        r = await client.get("/api/v1/billing/health")
        assert r.status_code == 200
        assert r.json()["service"] == "billing"

    @pytest.mark.asyncio
    async def test_search_health(self, client: AsyncClient):
        r = await client.get("/api/v1/search/health")
        assert r.status_code == 200
        assert r.json()["service"] == "vector-search"

    @pytest.mark.asyncio
    async def test_innovation_health(self, client: AsyncClient):
        r = await client.get("/api/v1/innovations/health")
        assert r.status_code == 200
        assert r.json()["service"] == "innovation"


# ============================================================================
# 2. Auth Service
# ============================================================================

class TestAuthEndpoints:
    @pytest.mark.asyncio
    async def test_register(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_user = MagicMock()
        mock_user.id = "u_new"
        mock_user.email = "user@acme.com"
        mock_user.full_name = "Jane Recruiter"
        mock_user.role = MagicMock(value="candidate")

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        mock_session.add = MagicMock()

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.post("/api/v1/auth/register", json={
            "email": "user@acme.com",
            "full_name": "Jane Recruiter",
            "password": "SecureP@ss123",
            "role": "candidate",
        })
        assert r.status_code == 200
        body = r.json()
        assert body["created"] is True
        assert body["email"] == "user@acme.com"

    @pytest.mark.asyncio
    async def test_register_duplicate(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_result = MagicMock()
        existing_user = MagicMock()
        mock_result.scalar_one_or_none.return_value = existing_user

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=mock_result)

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.post("/api/v1/auth/register", json={
            "email": "dup@acme.com",
            "full_name": "Dup User",
            "password": "SecureP@ss123",
            "role": "candidate",
        })
        assert r.status_code == 409


# ============================================================================
# 3. Candidate Service
# ============================================================================

class TestCandidateEndpoints:
    @pytest.mark.asyncio
    async def test_list_candidates(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_count_result = MagicMock()
        mock_count_result.scalar_one.return_value = 0

        mock_list_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = []
        mock_list_result.scalars.return_value = mock_scalars

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(side_effect=[mock_count_result, mock_list_result])

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.get("/api/v1/candidates/")
        assert r.status_code == 200
        body = r.json()
        assert "data" in body
        assert body["total"] == 0

    @pytest.mark.asyncio
    async def test_create_candidate(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_existing = MagicMock()
        mock_existing.scalar_one_or_none.return_value = None
        mock_existing.scalar_one.return_value = 0  # candidates counted for the plan limit

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=mock_existing)
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        mock_session.add = MagicMock()

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.post("/api/v1/candidates/", json={
            "email": "new@email.com",
            "full_name": "New Candidate",
        })
        assert r.status_code == 200
        body = r.json()
        assert body["created"] is True

    @pytest.mark.asyncio
    async def test_get_candidate(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_candidate = MagicMock()
        mock_candidate.id = "c1"
        mock_candidate.email = "test@email.com"
        mock_candidate.full_name = "Test User"
        mock_candidate.phone = None
        mock_candidate.location = "NYC"
        mock_candidate.linkedin_url = None
        mock_candidate.status = MagicMock(value="new")
        mock_candidate.source = "linkedin"
        mock_candidate.notes = None
        mock_candidate.created_at = "2025-01-01T00:00:00Z"
        mock_candidate.updated_at = "2025-01-01T00:00:00Z"

        mock_candidate_result = MagicMock()
        mock_candidate_result.scalar_one_or_none.return_value = mock_candidate

        mock_profile = MagicMock()
        mock_profile.summary = "Senior engineer"
        mock_profile.seniority_level = "senior"
        mock_profile.years_experience = 8
        mock_profile.domains = '["backend", "distributed"]'
        mock_profile.education = "BS CS"
        mock_profile.languages = "English"

        mock_profile_result = MagicMock()
        mock_profile_result.scalar_one_or_none.return_value = mock_profile

        mock_skills_result = MagicMock()
        mock_skills_result.all.return_value = []

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(side_effect=[mock_candidate_result, mock_profile_result, mock_skills_result])

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.get("/api/v1/candidates/c1")
        assert r.status_code == 200
        body = r.json()
        assert body["id"] == "c1"

    @pytest.mark.asyncio
    async def test_get_candidate_not_found(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=mock_result)

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.get("/api/v1/candidates/nonexistent")
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_update_candidate(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_candidate = MagicMock()
        mock_candidate.id = "c1"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_candidate

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.flush = AsyncMock()
        mock_session.add = MagicMock()

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.put("/api/v1/candidates/c1", json={"full_name": "Updated Name"})
        assert r.status_code == 200
        body = r.json()
        assert body["updated"] is True

    @pytest.mark.asyncio
    async def test_delete_candidate(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_candidate = MagicMock()
        mock_candidate.id = "c1"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_candidate

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.delete = AsyncMock()
        mock_session.flush = AsyncMock()

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.delete("/api/v1/candidates/c1")
        assert r.status_code == 200
        body = r.json()
        assert body["deleted"] is True

    @pytest.mark.asyncio
    async def test_enrich_candidate(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_candidate = MagicMock()
        mock_candidate.id = "c1"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_candidate

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=mock_result)

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.post("/api/v1/candidates/c1/enrich")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "processing"
        assert body["candidate_id"] == "c1"

    @pytest.mark.asyncio
    async def test_match_candidate(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_candidate = MagicMock()
        mock_candidate.id = "c1"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_candidate

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=mock_result)

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.post("/api/v1/candidates/c1/match")
        assert r.status_code == 200
        body = r.json()
        assert "matches" in body
        assert body["candidate_id"] == "c1"


# ============================================================================
# 4. Job Service
# ============================================================================

class TestJobEndpoints:
    @pytest.mark.asyncio
    async def test_list_jobs(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_count_result = MagicMock()
        mock_count_result.scalar_one.return_value = 0

        mock_list_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = []
        mock_list_result.scalars.return_value = mock_scalars

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(side_effect=[mock_count_result, mock_list_result])

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.get("/api/v1/jobs/")
        assert r.status_code == 200
        body = r.json()
        assert "data" in body
        assert body["total"] == 0

    @pytest.mark.asyncio
    async def test_create_job(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_existing = MagicMock()
        mock_existing.scalar_one_or_none.return_value = None
        mock_existing.scalar_one.return_value = 0  # jobs counted for the plan limit

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=mock_existing)
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        mock_session.add = MagicMock()

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.post("/api/v1/jobs/", json={
            "title": "New Job",
            "description": "Job description",
            "department": "Engineering",
            "location": "Remote",
        })
        assert r.status_code == 200
        body = r.json()
        assert body["created"] is True

    @pytest.mark.asyncio
    async def test_get_job(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_job = MagicMock()
        mock_job.id = "j1"
        mock_job.title = "Senior Engineer"
        mock_job.description = "Build things"
        mock_job.department = "Engineering"
        mock_job.location = "Remote"
        mock_job.remote_policy = "hybrid"
        mock_job.job_type = MagicMock(value="full_time")
        mock_job.seniority_required = "senior"
        mock_job.salary_min = 100000
        mock_job.salary_max = 200000
        mock_job.currency = "USD"
        mock_job.required_skills = "[]"
        mock_job.preferred_skills = "[]"
        mock_job.status = MagicMock(value="open")
        mock_job.applicants_count = 5
        mock_job.created_at = "2025-01-01T00:00:00Z"
        mock_job.updated_at = "2025-01-01T00:00:00Z"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_job

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=mock_result)

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.get("/api/v1/jobs/j1")
        assert r.status_code == 200
        body = r.json()
        assert body["id"] == "j1"

    @pytest.mark.asyncio
    async def test_get_job_not_found(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=mock_result)

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.get("/api/v1/jobs/nonexistent")
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_update_job(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_job = MagicMock()
        mock_job.id = "j1"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_job

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.flush = AsyncMock()
        mock_session.add = MagicMock()

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.put("/api/v1/jobs/j1", json={"title": "Updated Title"})
        assert r.status_code == 200
        body = r.json()
        assert body["updated"] is True

    @pytest.mark.asyncio
    async def test_delete_job(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_job = MagicMock()
        mock_job.id = "j1"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_job

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.delete = AsyncMock()
        mock_session.flush = AsyncMock()

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.delete("/api/v1/jobs/j1")
        assert r.status_code == 200
        body = r.json()
        assert body["deleted"] is True

    @pytest.mark.asyncio
    async def test_get_matched_candidates(self, client: AsyncClient):
        from shared.core.database import get_db_dependency

        mock_job = MagicMock()
        mock_job.id = "j1"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_job

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=mock_result)

        async def override_db():
            yield mock_session

        client._transport.app.dependency_overrides[get_db_dependency] = override_db

        r = await client.get("/api/v1/jobs/j1/candidates")
        assert r.status_code == 200
        body = r.json()
        assert "matched_candidates" in body
        assert body["job_id"] == "j1"


# ============================================================================
# 5. Interview Service
# ============================================================================

class TestInterviewEndpoints:


    @pytest.mark.asyncio
    async def test_create_interview(self, client: AsyncClient):
        r = await client.post("/api/v1/interviews/", json={
            "candidate_id": "c1",
            "job_id": "j1",
            "interview_type": "pair_programming",
        })
        assert r.status_code == 200
        assert r.json()["created"] is True

    @pytest.mark.asyncio
    async def test_start_interview(self, client: AsyncClient):
        r = await client.post("/api/v1/interviews/i1/start")
        assert r.status_code == 200
        assert r.json()["status"] == "in_progress"

    @pytest.mark.asyncio
    async def test_complete_interview(self, client: AsyncClient):
        r = await client.post("/api/v1/interviews/i1/complete")
        assert r.status_code == 200
        assert r.json()["status"] == "completed"

    @pytest.mark.asyncio
    async def test_submit_feedback(self, client: AsyncClient):
        r = await client.post("/api/v1/interviews/i1/feedback")
        assert r.status_code == 200
        assert r.json()["feedback_submitted"] is True

    @pytest.mark.asyncio
    async def test_get_transcript(self, client: AsyncClient):
        r = await client.get("/api/v1/interviews/i1/transcript")
        assert r.status_code == 200
        body = r.json()
        assert "transcript" in body
        assert "total_messages" in body

    @pytest.mark.asyncio
    async def test_get_interview_analytics(self, client: AsyncClient):
        r = await client.get("/api/v1/interviews/i1/analytics")
        assert r.status_code == 200
        assert "analytics" in r.json()


# ============================================================================
# 6. PPE Service
# ============================================================================

class TestPPEEndpoints:
    @pytest.mark.asyncio
    async def test_list_problems(self, client: AsyncClient):
        r = await client.get("/api/v1/ppe/problems")
        assert r.status_code == 200
        body = r.json()
        assert "problems" in body
        assert body["total"] >= 1

    @pytest.mark.asyncio
    async def test_list_problems_filter_difficulty(self, client: AsyncClient):
        r = await client.get("/api/v1/ppe/problems?difficulty=easy")
        assert r.status_code == 200
        for p in r.json()["problems"]:
            assert p["difficulty"] == "easy"

    @pytest.mark.asyncio
    async def test_get_problem(self, client: AsyncClient):
        r = await client.get("/api/v1/ppe/problems/p1")
        assert r.status_code == 200
        body = r.json()
        assert body["id"] == "p1"
        assert body["title"] == "Two Sum"
        assert "starter_code" in body

    @pytest.mark.asyncio
    async def test_get_problem_not_found(self, client: AsyncClient):
        r = await client.get("/api/v1/ppe/problems/nonexistent")
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_create_session(self, client: AsyncClient):
        r = await client.post("/api/v1/ppe/sessions", json={
            "problem_id": "p1",
            "language": "python",
        })
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "created"
        assert body["problem_id"] == "p1"

    @pytest.mark.asyncio
    async def test_create_session_invalid_problem(self, client: AsyncClient):
        r = await client.post("/api/v1/ppe/sessions", json={
            "problem_id": "nonexistent",
        })
        assert r.status_code == 404


    @pytest.mark.asyncio
    async def test_get_session_not_found(self, client: AsyncClient):
        r = await client.get("/api/v1/ppe/sessions/nonexistent")
        assert r.status_code == 404


    @pytest.mark.asyncio
    async def test_execute_code_session_not_found(self, client: AsyncClient):
        r = await client.post("/api/v1/ppe/sessions/nonexistent/execute", json={
            "code": "pass",
        })
        assert r.status_code == 404


    @pytest.mark.asyncio
    async def test_request_hint_not_found(self, client: AsyncClient):
        r = await client.post("/api/v1/ppe/sessions/nonexistent/hint")
        assert r.status_code == 404


# ============================================================================
# 7. AI Orchestrator
# ============================================================================

class TestAIOrchestratorEndpoints:
    @pytest.mark.asyncio
    async def test_list_agents(self, client: AsyncClient):
        r = await client.get("/api/v1/ai/agents")
        assert r.status_code == 200
        body = r.json()
        assert "agents" in body
        assert body["total"] >= 1


    @pytest.mark.asyncio
    async def test_orchestrate_agent_not_found(self, client: AsyncClient):
        r = await client.post("/api/v1/ai/orchestrate", json={
            "agent_type": "nonexistent_agent",
            "input": {},
        })
        assert r.status_code == 404


    @pytest.mark.asyncio
    async def test_create_task_not_found(self, client: AsyncClient):
        r = await client.post("/api/v1/ai/tasks", json={
            "agent_type": "nonexistent",
            "payload": {},
        })
        assert r.status_code == 404


# ============================================================================
# 8. Analytics Service
# ============================================================================

class TestAnalyticsEndpoints:


    @pytest.mark.asyncio
    async def test_time_to_hire(self, client: AsyncClient):
        r = await client.get("/api/v1/analytics/time-to-hire")
        assert r.status_code == 200
        body = r.json()
        assert "average_days" in body
        assert "by_stage" in body


# ============================================================================
# 9. Workflow Engine
# ============================================================================

class TestWorkflowEndpoints:

    @pytest.mark.asyncio
    async def test_list_workflows_filter(self, client: AsyncClient):
        r = await client.get("/api/v1/workflows/?status=active")
        assert r.status_code == 200
        for w in r.json()["workflows"]:
            assert w["status"] == "active"


    @pytest.mark.asyncio
    async def test_list_executions(self, client: AsyncClient):
        # Trigger first to create an execution
        await client.post("/api/v1/workflows/w2/trigger")

        r = await client.get("/api/v1/workflows/w2/executions")
        assert r.status_code == 200
        body = r.json()
        assert "executions" in body


# ============================================================================
# 10. Notification Service
# ============================================================================

class TestNotificationEndpoints:
    @pytest.mark.asyncio
    async def test_list_notifications(self, client: AsyncClient):
        r = await client.get("/api/v1/notifications/")
        assert r.status_code == 200
        body = r.json()
        assert "notifications" in body
        assert "total" in body
        assert "unread_count" in body

    @pytest.mark.asyncio
    async def test_list_notifications_filter_read(self, client: AsyncClient):
        r = await client.get("/api/v1/notifications/?read=false")
        assert r.status_code == 200

    @pytest.mark.asyncio
    async def test_list_notifications_filter_type(self, client: AsyncClient):
        r = await client.get("/api/v1/notifications/?type=info")
        assert r.status_code == 200


    @pytest.mark.asyncio
    async def test_mark_read(self, client: AsyncClient):
        r = await client.post("/api/v1/notifications/n3/read")
        assert r.status_code == 200
        assert r.json()["read"] is True


    @pytest.mark.asyncio
    async def test_mark_all_read(self, client: AsyncClient):
        r = await client.post("/api/v1/notifications/read-all")
        assert r.status_code == 200
        assert "marked_read" in r.json()


# ============================================================================
# 11. SSO Service
# ============================================================================

class TestSSOEndpoints:
    @pytest.mark.asyncio
    async def test_list_providers(self, client: AsyncClient):
        r = await client.get("/api/v1/sso/providers")
        assert r.status_code == 200
        body = r.json()
        assert "providers" in body
        assert body["total"] >= 1
        provider_ids = [p["id"] for p in body["providers"]]
        assert "google" in provider_ids
        assert "microsoft" in provider_ids
        assert "linkedin" in provider_ids
        assert "apple" in provider_ids

    @pytest.mark.asyncio
    async def test_authorize_url(self, client: AsyncClient):
        r = await client.get(
            "/api/v1/sso/providers/google/authorize",
            params={"redirect_uri": "http://localhost:3000/callback", "state": "test123"},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["provider"] == "google"
        assert "authorization_url" in body

    @pytest.mark.asyncio
    async def test_authorize_url_not_found(self, client: AsyncClient):
        r = await client.get(
            "/api/v1/sso/providers/nonexistent/authorize",
            params={"redirect_uri": "http://localhost"},
        )
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_sso_callback(self, client: AsyncClient):
        r = await client.post("/api/v1/sso/providers/google/callback", json={
            "code": "auth_code_123",
            "state": "test123",
        })
        assert r.status_code == 200
        body = r.json()
        assert "access_token" in body
        assert body["provider"] == "google"
        assert body["is_new_user"] is True

    @pytest.mark.asyncio
    async def test_sso_callback_not_found(self, client: AsyncClient):
        r = await client.post("/api/v1/sso/providers/nonexistent/callback", json={
            "code": "test",
        })
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_get_userinfo(self, client: AsyncClient):
        # Get a token via callback
        callback_resp = await client.post("/api/v1/sso/providers/google/callback", json={
            "code": "test_code",
        })
        token = callback_resp.json()["access_token"]

        r = await client.get(
            "/api/v1/sso/userinfo",
            params={"authorization": f"Bearer {token}"},
        )
        assert r.status_code == 200
        body = r.json()
        assert "user" in body
        assert body["provider"] == "google"

    @pytest.mark.asyncio
    async def test_get_userinfo_no_token(self, client: AsyncClient):
        r = await client.get("/api/v1/sso/userinfo")
        assert r.status_code == 401

    @pytest.mark.asyncio
    async def test_get_userinfo_invalid_token(self, client: AsyncClient):
        r = await client.get(
            "/api/v1/sso/userinfo",
            params={"authorization": "Bearer invalid_token"},
        )
        assert r.status_code == 401

    @pytest.mark.asyncio
    async def test_unlink_provider(self, client: AsyncClient):
        # Link first
        callback_resp = await client.post("/api/v1/sso/providers/linkedin/callback", json={
            "code": "test_code",
        })
        token = callback_resp.json()["access_token"]

        r = await client.delete(
            "/api/v1/sso/unlink/linkedin",
            params={"authorization": f"Bearer {token}"},
        )
        assert r.status_code == 200
        assert r.json()["unlinked"] is True

    @pytest.mark.asyncio
    async def test_unlink_no_token(self, client: AsyncClient):
        r = await client.delete("/api/v1/sso/unlink/google")
        assert r.status_code == 401


# ============================================================================
# 12. Compliance Service
# ============================================================================

class TestComplianceEndpoints:

    @pytest.mark.asyncio
    async def test_list_policies(self, client: AsyncClient):
        r = await client.get("/api/v1/compliance/policies")
        assert r.status_code == 200
        body = r.json()
        assert "data" in body
        assert body["total"] >= 1

    @pytest.mark.asyncio
    async def test_list_consent(self, client: AsyncClient):
        r = await client.get("/api/v1/compliance/consent")
        assert r.status_code == 200
        body = r.json()
        assert "data" in body

    @pytest.mark.asyncio
    async def test_record_consent(self, client: AsyncClient):
        r = await client.post("/api/v1/compliance/consent", json={
            "candidate_id": "c1",
            "type": "data_processing",
            "granted": True,
            "purpose": "Recruitment evaluation",
        })
        assert r.status_code == 200
        assert r.json()["recorded"] is True


    @pytest.mark.asyncio
    async def test_data_retention(self, client: AsyncClient):
        r = await client.get("/api/v1/compliance/retention")
        assert r.status_code == 200
        assert "policies" in r.json()


    @pytest.mark.asyncio
    async def test_compliance_check(self, client: AsyncClient):
        r = await client.post("/api/v1/compliance/check", json={"framework": "gdpr"})
        assert r.status_code == 200
        body = r.json()
        assert body["framework"] == "gdpr"
        assert body["passed"] > 0

    @pytest.mark.asyncio
    async def test_compliance_report(self, client: AsyncClient):
        r = await client.get("/api/v1/compliance/report", params={"period": "2025-01"})
        assert r.status_code == 200
        body = r.json()
        assert "overall_score" in body


# ============================================================================
# 13. Billing Service
# ============================================================================

class TestBillingEndpoints:
    @pytest.mark.asyncio
    async def test_list_plans(self, client: AsyncClient):
        r = await client.get("/api/v1/billing/plans")
        assert r.status_code == 200
        body = r.json()
        assert "data" in body
        assert body["total"] == 4


# ============================================================================
# 14. Vector Search Service
# ============================================================================


# ============================================================================
# 15. Innovation Service
# ============================================================================
