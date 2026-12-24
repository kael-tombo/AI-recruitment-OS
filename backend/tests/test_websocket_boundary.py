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
    with TestClient(main.app).websocket_connect("/api/v1/ws/ws/x") as ws:
        ws.send_json({"action": "auth", "token": _token("candidate")})
        with pytest.raises(WebSocketDisconnect):
            ws.receive_json()


def test_the_operator_can_use_the_relay():
    with TestClient(main.app).websocket_connect("/api/v1/ws/ws/x") as ws:
        ws.send_json({"action": "auth", "token": _token("super_admin")})
        ws.send_json({"type": "heartbeat"})
        assert ws.receive_json()["type"] == "heartbeat"


def test_nobody_receives_a_token_for_another_person():
    """Joining a room returned an access token for the user id in the request."""
    client = TestClient(main.app)
    headers = {"Authorization": f"Bearer {_token('candidate')}"}
    rooms = "/api/v1/ws/realtime/rooms"
    assert client.post(rooms, json={"room_id": "r"}, headers=headers).status_code == 501
    response = client.post(f"{rooms}/r/join", json={"user_id": "the-admin"}, headers=headers)
    assert response.status_code == 501
    assert "token" not in response.json()
