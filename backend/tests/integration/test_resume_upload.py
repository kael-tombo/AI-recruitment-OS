"""The resume endpoints are private. ``test_resume_slice.py`` covers what they do.

An older version accepted a resume from anyone, for any candidate, and kept it in memory.
"""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

pytestmark = [pytest.mark.integration, pytest.mark.resume]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "method, path",
    [("POST", "/upload"), ("GET", "/"), ("GET", "/some-id"), ("DELETE", "/some-id"), ("GET", "/some-id/parsed")],
)
async def test_resumes_need_a_signed_in_person(method: str, path: str):
    from main import app

    files = {"file": ("cv.txt", b"Test User", "text/plain")} if method == "POST" else None
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.request(
            method, f"/api/v1/resumes{path}", files=files, headers={"Authorization": "Bearer not-a-token"}
        )
    assert resp.status_code == 401
