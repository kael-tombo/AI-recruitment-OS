"""Tests for the new production endpoints (exports, webhooks, search,
calendar, health, activity, onboarding, support, batch, background jobs).

Designed to:
- Hit the live unified app via ASGITransport (no Docker required for tests)
- Cover happy paths + a few key error cases
- Stay fast (<3s)
"""
from __future__ import annotations

import asyncio
import io
import json
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from shared.core.security import create_access_token


pytestmark = [pytest.mark.integration]


def _auth_headers(tenant_id: str = "default", role: str = "recruiter") -> dict[str, str]:
    token = create_access_token({
        "sub": "test-user",
        "email": "test@test.com",
        "role": role,
        "tenant_id": tenant_id,
    })
    return {"Authorization": f"Bearer {token}"}


OPERATOR = _auth_headers(role="super_admin")


@pytest_asyncio.fixture(scope="function")
async def client() -> AsyncGenerator[AsyncClient, None]:
    from main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test", headers=_auth_headers()) as ac:
        yield ac


# ────────────────────────────────────────────────────────────────────────────
# Exports
# ────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_export_health(client: AsyncClient):
    resp = await client.get("/api/v1/exports/health")
    assert resp.status_code == 200
    assert resp.json()["service"] == "export"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "path",
    [
        "exports/candidates?format=csv",
        "analytics/export/candidates?format=csv",
        "exports/jobs?format=xlsx",
        "exports/interviews?format=csv",
        "exports/recruitment-funnel?format=pdf",
        "exports/time-to-hire?format=xlsx&department=engineering",
    ],
)
async def test_exports_are_withheld(client: AsyncClient, path: str):
    """They used to return files of generated rows."""
    assert (await client.get(f"/api/v1/{path}")).status_code == 501


@pytest.mark.asyncio
async def test_export_unsupported_format(client: AsyncClient):
    resp = await client.get("/api/v1/exports/candidates?format=docx")
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_export_list_is_empty(client: AsyncClient):
    resp = await client.get("/api/v1/exports/")
    assert resp.status_code == 200
    assert resp.json()["total"] == 0


# ────────────────────────────────────────────────────────────────────────────
# Webhooks
# ────────────────────────────────────────────────────────────────────────────
#
# The webhook endpoints were migrated from an in-memory implementation
# (``apps/webhooks_service``) to a SQLModel-backed, auth-aware
# implementation (``apps/webhook_service``).  The full coverage of the
# new implementation lives in ``tests/test_webhooks.py`` (it owns its
# own minimal FastAPI app + in-memory DB so it can run without the
# production database).  Smoke tests against the unified ``main.app``
# used to live here; they were removed when the in-memory service was
# replaced because they no longer reflect the current behaviour.
#


# ────────────────────────────────────────────────────────────────────────────
# Search (global)
# ────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_global_search_all(client: AsyncClient):
    resp = await client.get("/api/v1/global-search/?q=Python&type=all&limit=10")
    assert resp.status_code == 200
    body = resp.json()
    assert "results" in body
    assert "grouped" in body
    assert body["query"] == "Python"


@pytest.mark.asyncio
async def test_global_search_via_search_alias(client: AsyncClient):
    resp = await client.get("/api/v1/search/?q=Python&type=all&limit=10")
    assert resp.status_code == 200
    assert resp.json()["query"] == "Python"


@pytest.mark.asyncio
async def test_search_suggest(client: AsyncClient):
    resp = await client.get("/api/v1/global-search/suggest?q=Sa")
    assert resp.status_code == 200
    body = resp.json()
    assert "suggestions" in body


@pytest.mark.asyncio
async def test_search_recent_round_trip(client: AsyncClient):
    headers = {"X-User-ID": "tester-recent"}
    await client.get("/api/v1/global-search/?q=Kubernetes", headers=headers)
    recent = await client.get("/api/v1/global-search/recent", headers=headers)
    assert recent.status_code == 200
    body = recent.json()
    assert body["total"] >= 1
    assert any(item["query"] == "Kubernetes" for item in body["data"])


@pytest.mark.asyncio
async def test_search_clear_recent(client: AsyncClient):
    headers = {"X-User-ID": "tester-clear"}
    await client.get("/api/v1/global-search/?q=Sql", headers=headers)
    resp = await client.delete("/api/v1/global-search/recent", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["cleared"] is True


# ────────────────────────────────────────────────────────────────────────────
# Calendar
# ────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_calendar_connection_is_withheld(client: AsyncClient):
    """It used to report a connection to Google that did not exist."""
    for path in ("connect/google", "callback/google?code=x&state=invalid"):
        assert (await client.get(f"/api/v1/calendar/{path}")).status_code == 501


@pytest.mark.asyncio
async def test_calendar_events_requires_connection(client: AsyncClient):
    headers = {"X-User-ID": "cal-no-connect"}
    resp = await client.get("/api/v1/calendar/events", headers=headers)
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_calendar_availability(client: AsyncClient):
    headers = {"X-User-ID": "cal-avail-1"}
    resp = await client.get("/api/v1/calendar/availability?duration=30", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert "slots" in body
    assert "busy" in body


# ────────────────────────────────────────────────────────────────────────────
# Health
# ────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_health_services_are_for_the_operator(client: AsyncClient):
    assert (await client.get("/api/v1/health/services")).status_code == 403
    resp = await client.get("/api/v1/health/services", headers=OPERATOR)
    # Either 200 (healthy/degraded) or 503 (unhealthy)
    assert resp.status_code in (200, 503)
    body = resp.json()
    assert body["status"] in ("healthy", "degraded", "unhealthy")
    assert "services" in body
    assert "summary" in body


@pytest.mark.asyncio
async def test_health_specific_service(client: AsyncClient):
    resp = await client.get("/api/v1/health/services/database", headers=OPERATOR)
    assert resp.status_code == 200
    assert resp.json()["name"] == "database"


@pytest.mark.asyncio
async def test_health_unknown_service(client: AsyncClient):
    resp = await client.get("/api/v1/health/services/doesnotexist", headers=OPERATOR)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_health_live_probe(client: AsyncClient):
    resp = await client.get("/api/v1/health/live")
    assert resp.status_code == 200
    assert resp.json()["live"] is True


@pytest.mark.asyncio
async def test_health_version(client: AsyncClient):
    resp = await client.get("/api/v1/health/version")
    assert resp.status_code == 200
    assert "version" in resp.json()


# ────────────────────────────────────────────────────────────────────────────
# Activity
# ────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_activity_recent(client: AsyncClient):
    resp = await client.get("/api/v1/activity/recent?limit=10")
    assert resp.status_code == 200
    assert isinstance(resp.json()["data"], list)


@pytest.mark.asyncio
async def test_activity_me(client: AsyncClient):
    resp = await client.get("/api/v1/activity/me?limit=5", headers={"X-User-ID": "u_act_me"})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_activity_emit_and_mark_read(client: AsyncClient):
    create = await client.post(
        "/api/v1/activity/",
        json={
            "action": "candidate.created",
            "description": "New candidate Test User",
            "user_id": "u_emit",
        },
        headers={"X-Tenant-ID": "tenant-test"},
    )
    assert create.status_code == 200
    activity_id = create.json()["id"]

    mark = await client.post(
        f"/api/v1/activity/mark-read/{activity_id}",
        headers={"X-User-ID": "tester-mr"},
    )
    assert mark.status_code == 200
    assert mark.json()["read"] is True


@pytest.mark.asyncio
async def test_activity_actions_listing(client: AsyncClient):
    resp = await client.get("/api/v1/activity/actions")
    assert resp.status_code == 200
    assert "candidate.created" in resp.json()["actions"]


@pytest.mark.asyncio
async def test_activity_unread_count(client: AsyncClient):
    resp = await client.get(
        "/api/v1/activity/unread-count",
        headers={"X-User-ID": "tester-unread"},
    )
    assert resp.status_code == 200
    assert "unread" in resp.json()


# ────────────────────────────────────────────────────────────────────────────
# Onboarding
# ────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_onboarding_steps(client: AsyncClient):
    resp = await client.get("/api/v1/onboarding/steps")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 5
    assert any(s["id"] == "profile" for s in body["steps"])


@pytest.mark.asyncio
async def test_onboarding_status(client: AsyncClient):
    resp = await client.get(
        "/api/v1/onboarding/status", headers={"X-User-ID": "ob-user-1"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["completion_percent"] >= 0
    assert "next_step" in body


@pytest.mark.asyncio
async def test_onboarding_complete_step(client: AsyncClient):
    headers = {"X-User-ID": "ob-user-2"}
    resp = await client.post("/api/v1/onboarding/step/profile/complete", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["completed"] is True

    status = await client.get("/api/v1/onboarding/status", headers=headers)
    body = status.json()
    assert body["completed_steps"] >= 1


@pytest.mark.asyncio
async def test_onboarding_unknown_step(client: AsyncClient):
    resp = await client.post(
        "/api/v1/onboarding/step/does-not-exist/complete",
        headers={"X-User-ID": "ob-user-3"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_onboarding_skip_and_reset(client: AsyncClient):
    headers = {"X-User-ID": "ob-user-4"}
    skipped = await client.post("/api/v1/onboarding/skip", headers=headers)
    assert skipped.status_code == 200
    assert skipped.json()["skipped"] is True

    reset = await client.post("/api/v1/onboarding/reset", headers=headers)
    assert reset.status_code == 200
    assert reset.json()["reset"] is True


# ────────────────────────────────────────────────────────────────────────────
# Support
# ────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_support_create_and_get_ticket(client: AsyncClient):
    headers = {"X-User-ID": "sup-user-1"}
    create = await client.post(
        "/api/v1/support/tickets",
        json={"subject": "Cannot upload resume", "description": "Returns 500 on .docx", "priority": "high"},
        headers=headers,
    )
    assert create.status_code == 200
    tkt = create.json()
    assert tkt["status"] == "open"
    assert tkt["message_count"] == 1

    got = await client.get(f"/api/v1/support/tickets/{tkt['id']}")
    assert got.status_code == 200
    assert got.json()["id"] == tkt["id"]


@pytest.mark.asyncio
async def test_support_list_tickets(client: AsyncClient):
    headers = {"X-User-ID": "sup-list-1"}
    await client.post(
        "/api/v1/support/tickets",
        json={"subject": "ListTest", "description": "..."},
        headers=headers,
    )
    listed = await client.get("/api/v1/support/tickets", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] >= 1


@pytest.mark.asyncio
async def test_support_add_message_and_close(client: AsyncClient):
    headers = {"X-User-ID": "sup-msg-1"}
    create = await client.post(
        "/api/v1/support/tickets",
        json={"subject": "Question about API", "description": "blah"},
        headers=headers,
    )
    ticket_id = create.json()["id"]
    msg = await client.post(
        f"/api/v1/support/tickets/{ticket_id}/messages",
        json={"body": "Any update?"},
        headers=headers,
    )
    assert msg.status_code == 200

    close = await client.post(f"/api/v1/support/tickets/{ticket_id}/close?resolution=fixed")
    assert close.status_code == 200
    assert close.json()["status"] == "closed"


@pytest.mark.asyncio
async def test_support_404(client: AsyncClient):
    resp = await client.get("/api/v1/support/tickets/tkt_doesnotexist")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_support_stats(client: AsyncClient):
    resp = await client.get("/api/v1/support/stats", headers={"X-User-ID": "sup-stats-1"})
    assert resp.status_code == 200
    body = resp.json()
    assert "total" in body


# ────────────────────────────────────────────────────────────────────────────
# Batch
# ────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_batch_bulk_import_candidates(client: AsyncClient):
    payload = {
        "candidates": [
            {"email": f"bulk{i}@example.com", "full_name": f"Bulk {i}"}
            for i in range(5)
        ]
    }
    resp = await client.post("/api/v1/candidates/bulk-import", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["successful"] == 5
    assert body["failed"] == 0


@pytest.mark.asyncio
async def test_batch_bulk_import_handles_bad_emails(client: AsyncClient):
    payload = {
        "candidates": [
            {"email": "good@example.com", "full_name": "Good"},
            {"email": "no-at-sign", "full_name": "Bad"},
        ]
    }
    resp = await client.post("/api/v1/candidates/bulk-import", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["successful"] == 1
    assert body["failed"] == 1


@pytest.mark.asyncio
async def test_batch_bulk_update_candidates(client: AsyncClient):
    resp = await client.post(
        "/api/v1/candidates/bulk-update",
        json={"ids": ["c1", "c2", "c3"], "updates": {"status": "screening"}},
    )
    assert resp.status_code == 200
    assert resp.json()["successful"] == 3


@pytest.mark.asyncio
async def test_batch_bulk_delete_candidates(client: AsyncClient):
    resp = await client.post(
        "/api/v1/candidates/bulk-delete",
        json={"ids": ["c1", "c2"]},
    )
    assert resp.status_code == 200
    assert resp.json()["successful"] == 2


@pytest.mark.asyncio
async def test_batch_bulk_archive_jobs(client: AsyncClient):
    resp = await client.post(
        "/api/v1/jobs/bulk-archive",
        json={"ids": ["j1", "j2"], "reason": "closed by hiring manager"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["successful"] == 2


@pytest.mark.asyncio
async def test_batch_size_limit(client: AsyncClient):
    payload = {
        "candidates": [
            {"email": f"big{i}@example.com", "full_name": f"Big {i}"}
            for i in range(1001)
        ]
    }
    resp = await client.post("/api/v1/candidates/bulk-import", json=payload)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_batch_csv_import(client: AsyncClient):
    csv_data = "email,full_name,seniority_level\nuser1@e.com,User 1,senior\nuser2@e.com,User 2,mid\n"
    files = {"file": ("candidates.csv", csv_data.encode("utf-8"), "text/csv")}
    resp = await client.post("/api/v1/candidates/bulk-import-csv", files=files)
    assert resp.status_code == 200
    assert resp.json()["successful"] == 2


# ────────────────────────────────────────────────────────────────────────────
# Background Jobs
# ────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_background_jobs_are_for_the_operator(client: AsyncClient):
    assert (await client.get("/api/v1/background-jobs/stats")).status_code == 403
    for path in ("active", "history?limit=5"):
        resp = await client.get(f"/api/v1/background-jobs/{path}", headers=OPERATOR)
        assert resp.status_code == 200
        assert isinstance(resp.json()["data"], list)


@pytest.mark.asyncio
async def test_jobs_enqueue_then_cancel(client: AsyncClient):
    base = "/api/v1/background-jobs/"
    enq = await client.post(base, json={"name": "test.job", "args": {"foo": "bar"}}, headers=OPERATOR)
    assert enq.status_code == 200, enq.text
    job_id = enq.json()["id"]
    assert (await client.get(f"{base}{job_id}/status", headers=OPERATOR)).json()["status"] == "queued"
    cancel = await client.post(f"{base}{job_id}/cancel", headers=OPERATOR)
    assert cancel.json()["status"] == "cancelled"
    assert (await client.post(f"{base}job_doesnotexist/cancel", headers=OPERATOR)).status_code == 404
    assert (await client.get(f"{base}stats", headers=OPERATOR)).json()["total"] >= 1
