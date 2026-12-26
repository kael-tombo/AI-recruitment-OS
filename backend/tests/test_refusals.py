"""What the deployed API refuses, in one table.

The first versions of AIROS answered these routes with demo records (``c1``, ``j1``),
random analytics and open admin actions, and about 270 tests expected that. These
lists pin the opposite: withheld, reserved for an administrator, or not found.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from shared.core.security import create_access_token

pytestmark = [pytest.mark.integration]

WITHHELD = [
    "POST /api/v1/candidates/c1/match",
    "GET /api/v1/jobs/j1/candidates",
    "GET /api/v1/ai-evaluation/benchmarks",
    "GET /api/v1/analytics/ai-performance",
    "GET /api/v1/analytics/dashboard",
    "GET /api/v1/analytics/pipeline",
    "GET /api/v1/analytics/recruiter-productivity",
    "POST /api/v1/analytics/reports",
    "GET /api/v1/analytics/reports/report_1",
    "GET /api/v1/billing/invoices",
    "GET /api/v1/billing/payment-methods",
    "POST /api/v1/billing/payment-methods",
    "POST /api/v1/billing/subscribe",
    "GET /api/v1/billing/subscription",
    "GET /api/v1/billing/usage",
    "POST /api/v1/chat/candidate/schedule-interview",
    "POST /api/v1/compliance-automation/audit",
    "GET /api/v1/compliance-automation/status",
    "GET /api/v1/compliance/policies",
    "GET /api/v1/compliance/retention",
    "GET /api/v1/compliance/status",
    "GET /api/v1/innovations/candidate-experience/c1",
    "GET /api/v1/innovations/diversity-report",
    "POST /api/v1/candidates/c1/enrich",
    "POST /api/v1/compliance/check",
    "GET /api/v1/compliance/report",
    "POST /api/v1/interviews/i1/feedback",
    "GET /api/v1/jobs/j1/analytics",
    "POST /api/v1/screening/batch",
    "GET /api/v1/screening/results/j1",
    "POST /api/v1/screening/screen-candidate/c1",
    "POST /api/v1/screening/screen-job/j1",
    "POST /api/v1/ws/realtime/rooms",
    "GET /api/v1/ws/realtime/rooms/r1",
    "POST /api/v1/ws/realtime/rooms/r1/join",
    "POST /api/v1/ws/realtime/rooms/r1/leave",
]

NOT_FOR_A_RECRUITER = [
    "GET /api/v1/compliance/audit",
    "GET /api/v1/compliance/audit-log",
    "POST /api/v1/compliance/audit-log",
    "POST /api/v1/notifications/",
    "DELETE /api/v1/notifications/n1",
    "PUT /api/v1/notifications/n1",
    "POST /api/v1/tenants/",
    "DELETE /api/v1/tenants/t1",
    "PUT /api/v1/tenants/t1",
    "PUT /api/v1/tenants/t1/branding",
    "PUT /api/v1/tenants/t1/settings",
    "DELETE /api/v1/users/u1",
    "PUT /api/v1/users/u1",
    "GET /api/v1/users/u1/activity",
    "POST /api/v1/workflows/",
    "POST /api/v1/workflows/w1/activate",
]

NO_DEMO_RECORDS = [
    "GET /api/v1/ai-evaluation/evaluations/c1",
    "GET /api/v1/ai-evaluation/evaluations/eval_1/explain",
    "GET /api/v1/ai/agents/a1",
    "GET /api/v1/billing/invoices/inv_001",
    "POST /api/v1/billing/invoices/inv_001/pay",
    "DELETE /api/v1/billing/payment-methods/pm_1",
    "POST /api/v1/billing/payment-methods/pm_1/default",
    "POST /api/v1/billing/payments/process",
    "POST /api/v1/billing/subscription/cancel",
    "POST /api/v1/billing/subscription/reactivate",
    "GET /api/v1/billing/usage/breakdown",
    "DELETE /api/v1/candidates/c1",
    "GET /api/v1/candidates/c1",
    "PUT /api/v1/candidates/c1",
    "GET /api/v1/candidates/c1/enrichment-status",
    "GET /api/v1/candidates/c1/skills",
    "GET /api/v1/compliance-automation/data-retention",
    "POST /api/v1/compliance-automation/gdpr/export",
    "GET /api/v1/compliance/data-retention",
    "POST /api/v1/compliance/deletion",
    "POST /api/v1/compliance/export",
    "GET /api/v1/compliance/reports",
    "GET /api/v1/interviews/i1",
    "GET /api/v1/interviews/i1/analytics",
    "POST /api/v1/interviews/i1/complete",
    "POST /api/v1/interviews/i1/start",
    "GET /api/v1/interviews/i1/transcript",
    "DELETE /api/v1/jobs/j1",
    "GET /api/v1/jobs/j1",
    "PUT /api/v1/jobs/j1",
    "GET /api/v1/notifications/n1",
    "POST /api/v1/ppe/sessions/ppe1/complete",
    "GET /api/v1/ppe/sessions/ppe1/evaluation",
    "GET /api/v1/ppe/sessions/ppe1/progress",
    "POST /api/v1/ppe/sessions/ppe1/start",
    "GET /api/v1/resume-analysis/comparison/c1/c2",
    "POST /api/v1/resume-analysis/extract-skills",
    "GET /api/v1/resumes/r1",
    "GET /api/v1/resumes/r1/parsed",
    "POST /api/v1/resumes/r1/reparse",
    "POST /api/v1/scheduling/optimize-schedule",
    "POST /api/v1/scheduling/suggest-slots",
    "POST /api/v1/sso/providers/google/unlink",
    "GET /api/v1/sso/providers/google/userinfo",
    "GET /api/v1/talent-intelligence/competitor-analysis",
    "GET /api/v1/talent-intelligence/market-insights",
    "GET /api/v1/talent-intelligence/salary-benchmarks",
    "GET /api/v1/talent-intelligence/talent-pool",
    "GET /api/v1/tenants/t1",
    "GET /api/v1/tenants/t1/branding",
    "GET /api/v1/tenants/t1/settings",
    "GET /api/v1/users/u1",
    "GET /api/v1/workflows/w1",
    "POST /api/v1/workflows/w1/trigger",
]

EMPTY_IN_A_NEW_WORKSPACE = [
    "/api/v1/interviews/",
    "/api/v1/notifications/",
    "/api/v1/users/",
    "/api/v1/workflows/",
]


@pytest_asyncio.fixture
async def recruiter():
    from main import app

    token = create_access_token(
        {"sub": "r-1", "email": "r@example.com", "role": "recruiter", "tenant_id": f"t-{uuid4().hex[:8]}"}
    )
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test", headers={"Authorization": f"Bearer {token}"}
    ) as client:
        yield client


async def _status(client: AsyncClient, route: str) -> int:
    method, path = route.split()
    body = {} if method in ("POST", "PUT") else None
    return (await client.request(method, path, json=body)).status_code


@pytest.mark.parametrize("route", WITHHELD)
async def test_withheld(recruiter: AsyncClient, route: str):
    assert await _status(recruiter, route) == 501


@pytest.mark.parametrize("route", NOT_FOR_A_RECRUITER)
async def test_not_for_a_recruiter(recruiter: AsyncClient, route: str):
    assert await _status(recruiter, route) == 403


@pytest.mark.parametrize("route", NO_DEMO_RECORDS)
async def test_no_demo_records(recruiter: AsyncClient, route: str):
    assert await _status(recruiter, route) == 404


@pytest.mark.parametrize("path", EMPTY_IN_A_NEW_WORKSPACE)
async def test_a_new_workspace_is_empty(recruiter: AsyncClient, path: str):
    resp = await recruiter.get(path)
    assert resp.status_code == 200
    body = resp.json()
    if isinstance(body, dict):
        body = next(value for value in body.values() if isinstance(value, list))
    assert body == []
