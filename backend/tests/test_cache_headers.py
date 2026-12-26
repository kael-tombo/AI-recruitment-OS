"""Cache headers, checked with the rules a real server applies.

httpx's in-process transport accepts two response starts and a wrong
Content-Length. uvicorn closes the connection, so these tests are as strict.
"""
from __future__ import annotations

import pytest

from shared.middleware.cache_headers import CacheHeadersMiddleware
from shared.middleware.compression import CompressionMiddleware


def _app(status: int, body: bytes):
    async def app(_scope, _receive, send):
        headers = [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()), (b"x-other", b"1")]
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": body, "more_body": False})

    return app


async def _get(app, path="/api/v1/candidates/", headers=()):
    messages = []

    async def send(message):
        messages.append(message)

    await app({"type": "http", "method": "GET", "path": path, "headers": list(headers)}, None, send)
    starts = [m for m in messages if m["type"] == "http.response.start"]
    assert len(starts) == 1
    assert messages[0] is starts[0]
    body = b"".join(m["body"] for m in messages[1:])
    sent = starts[0]["headers"]
    lengths = [int(v) for n, v in sent if n.lower() == b"content-length"]
    assert lengths in ([], [len(body)])
    return starts[0]["status"], dict(sent), body


@pytest.mark.parametrize("wrap", [CacheHeadersMiddleware, lambda a: CompressionMiddleware(CacheHeadersMiddleware(a))])
async def test_an_unchanged_answer_is_a_valid_304(wrap):
    app, gzip = wrap(_app(200, b'{"a": 1}')), (b"accept-encoding", b"gzip")
    status, headers, _ = await _get(app, headers=[gzip])
    assert status == 200
    again = await _get(app, headers=[gzip, (b"if-none-match", headers[b"etag"])])
    assert (again[0], again[2]) == (304, b"")


@pytest.mark.parametrize("status", [401, 404, 501])
async def test_an_error_answer_is_sent_once(status):
    assert (await _get(CacheHeadersMiddleware(_app(status, b'{"detail": "no"}'))))[0] == status


@pytest.mark.parametrize("path", ["/api/v1/candidates/", "/api/v1/jobs/", "/api/v1/tenants/x"])
async def test_the_browser_always_asks_before_it_reuses_an_answer(path):
    _, headers, _ = await _get(CacheHeadersMiddleware(_app(200, b"{}")), path)
    assert headers[b"cache-control"] == b"private, no-cache"


async def test_resumes_are_never_stored_by_the_browser():
    _, headers, _ = await _get(CacheHeadersMiddleware(_app(200, b"{}")), "/api/v1/resumes/abc")
    assert headers[b"cache-control"] == b"no-store"
