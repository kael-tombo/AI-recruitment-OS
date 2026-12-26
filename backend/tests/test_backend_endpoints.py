"""Comprehensive backend endpoint tests for AI-ROS.

Tests every microservice router endpoint against the unified API gateway.
Uses httpx AsyncClient with ASGI transport (no real server needed).
"""

from __future__ import annotations

import sys
import os
from uuid import uuid4

import pytest
import pytest_asyncio

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from httpx import ASGITransport, AsyncClient

from shared.core.security import create_access_token


def _auth_headers(tenant_id: str = "default", role: str = "recruiter") -> dict[str, str]:
    token = create_access_token({
        "sub": "test-user",
        "email": "test@test.com",
        "role": role,
        "tenant_id": tenant_id,
    })
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture(scope="module")
async def client():
    from main import app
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
    async def test_tenant_health(self, client: AsyncClient):
        r = await client.get("/api/v1/tenants/health")
        assert r.status_code == 200
        assert r.json()["service"] == "tenant"

    @pytest.mark.asyncio
    async def test_user_health(self, client: AsyncClient):
        r = await client.get("/api/v1/users/health")
        assert r.status_code == 200
        assert r.json()["service"] == "user"

    @pytest.mark.asyncio
    async def test_candidate_health(self, client: AsyncClient):
        r = await client.get("/api/v1/candidates/health")
        assert r.status_code == 200
        assert r.json()["service"] == "candidate"

    @pytest.mark.asyncio
    async def test_resume_health(self, client: AsyncClient):
        r = await client.get("/api/v1/resumes/health")
        assert r.status_code == 200
        assert r.json()["service"] == "resume"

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
    async def test_ws_health(self, client: AsyncClient):
        r = await client.get("/api/v1/ws/health")
        assert r.status_code == 200
        assert r.json()["service"] == "websocket"

    @pytest.mark.asyncio
    async def test_resume_analysis_health(self, client: AsyncClient):
        r = await client.get("/api/v1/resume-analysis/health")
        assert r.status_code == 200
        assert r.json()["service"] == "resume-analysis"

    @pytest.mark.asyncio
    async def test_scheduling_health(self, client: AsyncClient):
        r = await client.get("/api/v1/scheduling/health")
        assert r.status_code == 200
        assert r.json()["service"] == "scheduling"

    @pytest.mark.asyncio
    async def test_fraud_health(self, client: AsyncClient):
        r = await client.get("/api/v1/fraud/health")
        assert r.status_code == 200
        assert r.json()["service"] == "fraud-detection"

    @pytest.mark.asyncio
    async def test_compliance_automation_health(self, client: AsyncClient):
        r = await client.get("/api/v1/compliance-automation/health")
        assert r.status_code == 200
        assert r.json()["service"] == "compliance-automation"

    @pytest.mark.asyncio
    async def test_ai_evaluation_health(self, client: AsyncClient):
        r = await client.get("/api/v1/ai-evaluation/health")
        assert r.status_code == 200
        assert r.json()["service"] == "ai-evaluation"

    @pytest.mark.asyncio
    async def test_talent_intelligence_health(self, client: AsyncClient):
        r = await client.get("/api/v1/talent-intelligence/health")
        assert r.status_code == 200
        assert r.json()["service"] == "talent-intelligence"

    @pytest.mark.asyncio
    async def test_workflow_automation_health(self, client: AsyncClient):
        r = await client.get("/api/v1/workflow-automation/health")
        assert r.status_code == 200
        assert r.json()["service"] == "workflow-automation"

    @pytest.mark.asyncio
    async def test_sso_health(self, client: AsyncClient):
        r = await client.get("/api/v1/sso/health")
        assert r.status_code == 200
        assert r.json()["service"] == "sso"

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
        email = f"{uuid4().hex}@example.com"
        r = await client.post("/api/v1/auth/register", json={
            "email": email,
            "full_name": "Jane Recruiter",
            "password": "SecureP@ss123",
            "role": "candidate",
        })
        assert r.status_code == 200
        body = r.json()
        assert body["created"] is True
        assert body["email"] == email

    @pytest.mark.asyncio
    async def test_login(self, client: AsyncClient):
        account = {"email": f"{uuid4().hex}@example.com", "password": "SecureP@ss123"}
        await client.post("/api/v1/auth/register", json={**account, "full_name": "Jane"})
        r = await client.post("/api/v1/auth/login", json=account)
        assert r.status_code == 200
        body = r.json()
        assert "access_token" in body
        assert body["token_type"] == "bearer"


    @pytest.mark.asyncio
    async def test_logout(self, client: AsyncClient):
        r = await client.post("/api/v1/auth/logout")
        assert r.status_code == 200
        assert r.json()["logged_out"] is True


# ============================================================================
# 3. Tenant Service
# ============================================================================

class TestTenantEndpoints:


    @pytest.mark.asyncio
    async def test_get_usage(self, client: AsyncClient):
        # The caller belongs to another tenant, so t1 does not exist for them.
        r = await client.get("/api/v1/tenants/t1/usage")
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_get_usage_history(self, client: AsyncClient):
        # The caller belongs to another tenant, so t1 does not exist for them.
        r = await client.get("/api/v1/tenants/t1/usage/history")
        assert r.status_code == 404


# ============================================================================
# 4. User Service
# ============================================================================


# ============================================================================
# 5. Candidate Service
# ============================================================================

class TestCandidateEndpoints:
    @pytest.mark.asyncio
    async def test_list_candidates(self, client: AsyncClient):
        person = {"email": f"{uuid4().hex}@example.com", "full_name": "Listed Candidate"}
        await client.post("/api/v1/candidates/", json=person)
        r = await client.get("/api/v1/candidates/")
        assert r.status_code == 200
        assert r.json()["total"] >= 1

    @pytest.mark.asyncio
    async def test_create_candidate(self, client: AsyncClient):
        r = await client.post("/api/v1/candidates/", json={
            "email": f"{uuid4().hex}@example.com",
            "full_name": "New Candidate",
        })
        assert r.status_code == 200
        assert r.json()["created"] is True


# ============================================================================
# 6. Resume Service
# ============================================================================


# ============================================================================
# 7. Job Service
# ============================================================================

class TestJobEndpoints:
    @pytest.mark.asyncio
    async def test_list_jobs(self, client: AsyncClient):
        await client.post("/api/v1/jobs/", json={"title": "Listed Job", "description": "d"})
        r = await client.get("/api/v1/jobs/")
        assert r.status_code == 200
        assert r.json()["total"] >= 1

    @pytest.mark.asyncio
    async def test_create_job(self, client: AsyncClient):
        r = await client.post("/api/v1/jobs/", json={
            "title": "New Job",
            "description": "Job description",
            "department": "Engineering",
            "location": "Remote",
        })
        assert r.status_code == 200
        assert r.json()["created"] is True


# ============================================================================
# 8. Interview Service
# ============================================================================

class TestInterviewEndpoints:
    @pytest.mark.asyncio
    async def test_list_interviews(self, client: AsyncClient):
        r = await client.get("/api/v1/interviews/")
        assert r.status_code == 200
        body = r.json()
        assert "data" in body

    @pytest.mark.asyncio
    async def test_list_interviews_filter(self, client: AsyncClient):
        r = await client.get("/api/v1/interviews/?candidate_id=c1")
        assert r.status_code == 200


    @pytest.mark.asyncio
    async def test_create_interview(self, client: AsyncClient):
        r = await client.post("/api/v1/interviews/", json={
            "candidate_id": "c1",
            "job_id": "j1",
            "interview_type": "technical",
        })
        assert r.status_code == 200
        assert r.json()["created"] is True


# ============================================================================
# 9. PPE Service
# ============================================================================

class TestPPEEndpoints:


    @pytest.mark.asyncio
    async def test_list_problems(self, client: AsyncClient):
        r = await client.get("/api/v1/ppe/problems")
        assert r.status_code == 200
        assert "problems" in r.json()

    @pytest.mark.asyncio
    async def test_get_problem(self, client: AsyncClient):
        r = await client.get("/api/v1/ppe/problems/p1")
        assert r.status_code == 200
        assert r.json()["id"] == "p1"


# ============================================================================
# 10. AI Orchestrator
# ============================================================================

class TestAIOrchestratorEndpoints:
    @pytest.mark.asyncio
    async def test_list_agents(self, client: AsyncClient):
        r = await client.get("/api/v1/ai/agents")
        assert r.status_code == 200
        assert r.json()["total"] >= 1


# ============================================================================
# 11. Analytics Service
# ============================================================================

class TestAnalyticsEndpoints:


    @pytest.mark.asyncio
    async def test_time_to_hire(self, client: AsyncClient):
        r = await client.get("/api/v1/analytics/time-to-hire")
        assert r.status_code == 200
        assert "average_days" in r.json()


# ============================================================================
# 12. Workflow Engine
# ============================================================================


# ============================================================================
# 13. Notification Service
# ============================================================================


# ============================================================================
# 14. Compliance Service
# ============================================================================

class TestComplianceEndpoints:

    @pytest.mark.asyncio
    async def test_list_policies(self, client: AsyncClient):
        r = await client.get("/api/v1/compliance/policies")
        assert r.status_code == 200
        assert r.json()["total"] >= 1


    @pytest.mark.asyncio
    async def test_list_consent(self, client: AsyncClient):
        r = await client.get("/api/v1/compliance/consent")
        assert r.status_code == 200
        assert "data" in r.json()

    @pytest.mark.asyncio
    async def test_record_consent(self, client: AsyncClient):
        r = await client.post("/api/v1/compliance/consent", json={
            "candidate_id": "c1",
            "type": "data_processing",
            "granted": True,
        })
        assert r.status_code == 200
        assert r.json()["recorded"] is True


    @pytest.mark.asyncio
    async def test_compliance_check(self, client: AsyncClient):
        r = await client.post("/api/v1/compliance/check?framework=gdpr")
        assert r.status_code == 501  # it always answered "45 of 47 passed"


# ============================================================================
# 15. Billing Service
# ============================================================================

class TestBillingEndpoints:
    @pytest.mark.asyncio
    async def test_list_plans(self, client: AsyncClient):
        r = await client.get("/api/v1/billing/plans")
        assert r.status_code == 200
        assert r.json()["total"] == 4


# ============================================================================
# 16. Vector Search Service
# ============================================================================


# ============================================================================
# 17. Resume Analysis Service
# ============================================================================


# ============================================================================
# 18. Scheduling Service
# ============================================================================

class TestSchedulingEndpoints:


    @pytest.mark.asyncio
    async def test_availability_is_withheld(self, client: AsyncClient):
        # It returned the same invented meetings for any id, and kept one list for all customers.
        r = await client.get("/api/v1/scheduling/availability/int1")
        assert r.status_code == 501
        r = await client.post("/api/v1/scheduling/availability", json={"interviewer_id": "int1"})
        assert r.status_code == 501


# ============================================================================
# 19. Fraud Detection Service
# ============================================================================

class TestFraudDetectionEndpoints:

    @pytest.mark.asyncio
    async def test_get_fraud_patterns(self, client: AsyncClient):
        r = await client.get("/api/v1/fraud/patterns")
        assert r.status_code == 200
        assert "patterns" in r.json()


# ============================================================================
# 20. Compliance Automation Service
# ============================================================================


# ============================================================================
# 21. AI Evaluation Service
# ============================================================================


# ============================================================================
# 22. Talent Intelligence Service
# ============================================================================


# ============================================================================
# 23. Workflow Automation Service
# ============================================================================

class TestWorkflowAutomationEndpoints:
    @pytest.mark.asyncio
    async def test_list_templates(self, client: AsyncClient):
        r = await client.get("/api/v1/workflow-automation/templates")
        assert r.status_code == 200
        assert r.json()["total"] >= 1


    @pytest.mark.asyncio
    async def test_list_executions(self, client: AsyncClient):
        r = await client.get("/api/v1/workflow-automation/executions/w1")
        assert r.status_code == 200
        assert "executions" in r.json()


# ============================================================================
# 24. SSO Service
# ============================================================================

class TestSSOEndpoints:
    @pytest.mark.asyncio
    async def test_list_providers(self, client: AsyncClient):
        r = await client.get("/api/v1/sso/providers")
        assert r.status_code == 200
        assert len(r.json()["providers"]) >= 1

    @pytest.mark.asyncio
    async def test_authorize_url(self, client: AsyncClient):
        r = await client.get("/api/v1/sso/providers/google/authorize?redirect_uri=http://localhost&state=test")
        assert r.status_code == 200
        assert "authorization_url" in r.json()

    @pytest.mark.asyncio
    async def test_sso_callback(self, client: AsyncClient):
        r = await client.post("/api/v1/sso/providers/google/callback", json={
            "provider": "google",
            "code": "test_code",
            "redirect_uri": "http://localhost",
        })
        assert r.status_code == 200
        assert "access_token" in r.json()


# ============================================================================
# 25. Innovation Service
# ============================================================================
