"""The API is private by default, and callers cannot choose their identity."""
from __future__ import annotations

import re

import pytest
from fastapi import FastAPI, Request, WebSocket
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from shared.core.security import create_access_token, create_refresh_token
from shared.middleware.default_deny import OPERATOR_ONLY, DefaultDenyMiddleware, is_public

# Public by design, and reviewed. A new entry here needs a reason in PUBLIC_ROUTES.
EXPECTED_PUBLIC = {
    "GET /",
    "GET /health",
    "GET /api/v1/health/live",
    "GET /api/v1/health/ready",
    "GET /api/v1/sso/providers",
    "GET /api/v1/sso/providers/{provider}/authorize",
    "GET /api/v1/sso/{provider}/callback",
    "POST /api/v1/sso/providers/{provider}/callback",
    "GET /api/v1/billing/plans",
    "GET /api/v1/billing/plans/{plan_id}",
    "POST /api/v1/billing/webhook",
    "POST /api/v1/contact",
    "POST /api/v1/decision-letters/open",
    "POST /api/v1/decision-letters/answer",
    "POST /api/v1/interview-transcripts/open",
    "POST /api/v1/interview-transcripts/answer",
    "POST /api/v1/brain/webhook",
}


def _auth(role="recruiter", tenant="tenant-a", sub="user-a") -> dict[str, str]:
    return {"Authorization": "Bearer " + create_access_token({"sub": sub, "role": role, "tenant_id": tenant})}


@pytest.fixture(scope="module")
def main_app():
    import main

    return main.app


def _routes(app):
    for route in app.routes:
        if isinstance(route, APIRoute):
            for method in sorted(route.methods):
                yield method, route.path


def test_only_reviewed_routes_are_public(main_app):
    public = {
        f"{method} {path}"
        for method, path in _routes(main_app)
        if is_public(method, re.sub(r"\{[^}]+\}", "x", path), production=True)
        and not path.startswith("/api/v1/auth/")
        and not re.fullmatch(r"/api/v1/[a-z-]+/health", path)
    }
    assert public == EXPECTED_PUBLIC


def test_every_other_route_answers_401_without_a_token(main_app):
    client = TestClient(main_app, raise_server_exceptions=False)
    checked = 0
    for method, path in _routes(main_app):
        concrete = re.sub(r"\{[^}]+\}", "x", path)
        if is_public(method, concrete, production=False):
            continue
        # A CSRF pair, so the answer comes from this boundary and not from CSRF.
        client.cookies.clear()
        response = client.request(method, concrete, headers={"x-csrf-token": "t", "cookie": "csrf_token=t"})
        assert response.status_code == 401, f"{method} {path} answered {response.status_code}"
        checked += 1
    assert checked > 400


@pytest.mark.parametrize("path", ["/api/v1/mailing/admin/tokens", "/api/v1/background-jobs/active", "/api/v1/ws/connections"])
def test_process_wide_stores_need_the_platform_operator(main_app, path):
    client = TestClient(main_app)
    assert client.get(path).status_code == 401
    assert client.get(path, headers=_auth("tenant_admin")).status_code == 403
    assert client.get(path, headers=_auth("super_admin")).status_code == 200
    assert path.startswith(OPERATOR_ONLY)


def test_anonymous_graphql_cannot_name_a_tenant(main_app):
    client = TestClient(main_app)
    response = client.post("/graphql/graphql", json={"query": "{ __typename }"}, headers={"X-Tenant-ID": "victim"})
    assert response.status_code == 401


def test_api_docs_are_hidden_in_production():
    assert is_public("GET", "/docs", production=False)
    assert not is_public("GET", "/docs", production=True)
    assert not is_public("GET", "/openapi.json", production=True)


@pytest.fixture
def echo():
    app = FastAPI()

    @app.get("/private")
    @app.post("/api/v1/contact")
    async def identity(request: Request):
        return {"tenant": request.headers.getlist("x-tenant-id"), "user": request.headers.getlist("x-user-id")}

    @app.websocket("/private-socket")
    async def socket(websocket: WebSocket):
        await websocket.accept()
        await websocket.send_text(websocket.headers["x-tenant-id"])
        await websocket.close()


    async def never(_claims) -> bool:  # suspension has its own tests
        return False

    app.add_middleware(DefaultDenyMiddleware, refusal=never)
    return TestClient(app)


def test_identity_headers_come_from_the_token(echo):
    spoofed = {"X-Tenant-ID": "victim", "X-User-ID": "victim"}
    assert echo.get("/private", headers={**_auth(), **spoofed}).json() == {"tenant": ["tenant-a"], "user": ["user-a"]}
    # On a public route there is no identity at all, spoofed or not.
    assert echo.post("/api/v1/contact", headers=spoofed).json() == {"tenant": [], "user": []}


def test_only_access_tokens_open_the_api(echo):
    refresh = create_refresh_token({"sub": "user-a", "tenant_id": "tenant-a"})
    for header in (f"Bearer {refresh}", "Bearer nonsense", "Basic dTpw", ""):
        assert echo.get("/private", headers={"Authorization": header}).status_code == 401


def test_sockets_need_a_token_and_not_in_the_url(echo):
    token = _auth()["Authorization"].split()[1]
    for url in ("/private-socket", f"/private-socket?token={token}"):
        with pytest.raises(WebSocketDisconnect), echo.websocket_connect(url):
            pass
    with echo.websocket_connect("/private-socket", headers=_auth()) as ws:
        assert ws.receive_text() == "tenant-a"
