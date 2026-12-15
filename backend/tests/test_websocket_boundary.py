"""A closed socket must not stop the API, and events must stay in their tenant."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocket, WebSocketDisconnect

import main
from apps.websocket_service.main import _next_message
from shared.core.security import create_access_token


def _token(role):
    return create_access_token({"sub": "u", "role": role, "tenant_id": "t_a"})


def _socket(*frames):
    queue = [{"type": "websocket.connect"}, *frames, {"type": "websocket.disconnect", "code": 1001}]

    async def receive():
        return queue.pop(0)

    async def send(_message):
        return None

    return WebSocket({"type": "websocket", "path": "/", "headers": [], "query_string": b""}, receive, send)


async def test_malformed_frames_are_skipped_and_a_disconnect_ends_the_loop():
    socket = _socket(
        {"type": "websocket.receive", "text": "{not json"},
        {"type": "websocket.receive", "bytes": b"x"},
        {"type": "websocket.receive", "text": "[1]"},
        {"type": "websocket.receive", "text": '{"action": "ping"}'},
    )
    await socket.accept()
    assert await _next_message(socket) == {"action": "ping"}
    with pytest.raises(WebSocketDisconnect):
        await _next_message(socket)


EVENT = {"event": "candidate.created", "data": {}, "tenant_id": "t_b"}


@pytest.mark.parametrize("role", ["candidate", "recruiter", "tenant_admin"])
@pytest.mark.parametrize(
    ("method", "path"),
    [("post", "broadcast"), ("post", "dashboard/broadcast"), ("post", "dashboard/send/u2"), ("get", "connections"), ("get", "broadcast-log")],
)
def test_only_the_operator_reaches_other_tenants(role, method, path):
    body = {"json": EVENT} if method == "post" else {}
    response = TestClient(main.app).request(method, f"/api/v1/ws/{path}", headers={"Authorization": f"Bearer {_token(role)}"}, **body)
    assert response.status_code == 403


def test_the_cross_tenant_relay_refuses_a_normal_user():
    with pytest.raises(WebSocketDisconnect), TestClient(main.app).websocket_connect(f"/api/v1/ws/ws/x?token={_token('candidate')}") as ws:
        ws.receive_json()
