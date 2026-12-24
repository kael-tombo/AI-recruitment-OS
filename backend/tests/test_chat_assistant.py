"""Tests for the Candidate AI Chat Assistant.

A stub stands in for the model, so the tests show what is sent to it.
"""
from __future__ import annotations

import os
import sys
from types import SimpleNamespace
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from shared.ai.chat_assistant import CandidateChatAssistant
from shared.ai.llm_router import LLMUnavailable
from shared.core.database import get_db_dependency
from shared.core.security import create_access_token


# ── Helpers ────────────────────────────────────────────────────────────────────


def _make_token(tenant_id: str, sub: str = "user", role: str = "admin") -> str:
    return create_access_token(
        {
            "sub": sub,
            "email": f"{sub}@{tenant_id}.test",
            "role": role,
            "tenant_id": tenant_id,
        }
    )


def _auth(tenant_id: str, sub: str = "user", role: str = "admin") -> dict[str, str]:
    return {"Authorization": f"Bearer {_make_token(tenant_id, sub, role)}"}


class StubModel:
    """Answers with fixed text and keeps the messages it received."""

    def __init__(self) -> None:
        self.messages: list[dict[str, str]] = []
        self.down = False

    async def complete(self, messages, **_kwargs):
        if self.down:
            raise LLMUnavailable("no provider")
        self.messages = messages
        return SimpleNamespace(content="Model answer", model="stub-1", provider="stub")


# ── Fixtures ───────────────────────────────────────────────────────────────────


@pytest_asyncio.fixture
async def engine():
    eng = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with eng.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    yield eng
    async with eng.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)
    await eng.dispose()


@pytest_asyncio.fixture
async def chat_client(engine, model) -> AsyncGenerator[AsyncClient, None]:
    from apps.chat_assistant.main import router

    app = FastAPI()
    app.include_router(router, prefix="/api/v1/chat")

    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def _override_db():
        async with factory() as s:
            try:
                yield s
                await s.commit()
            except Exception:
                await s.rollback()
                raise

    app.dependency_overrides[get_db_dependency] = _override_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def model(monkeypatch) -> StubModel:
    from apps.chat_assistant.main import _assistant

    stub = StubModel()
    monkeypatch.setattr(_assistant, "_router", stub)
    return stub


@pytest.fixture
def assistant(model) -> CandidateChatAssistant:
    return CandidateChatAssistant(router=model)


@pytest.mark.asyncio
async def test_questions_about_pay_go_to_the_model(assistant, model):
    """They used to get a fixed text about pay and benefits, whatever the employer offers."""
    result = await assistant.chat("cand-1", "What is the salary?", candidate_context={"full_name": "Alice Smith"})
    assert result["response"] == "Model answer"
    assert result["fallback"] is False
    assert "Alice Smith" in model.messages[0]["content"]
    assert model.messages[-1] == {"role": "user", "content": "What is the salary?"}


@pytest.mark.asyncio
@pytest.mark.parametrize(("path", "body"), [
    ("candidate", {"message": "What is the salary?"}),
    ("candidate/job-questions", {"job_id": "j", "question": "Is it remote?"}),
])
async def test_http_no_model_answers_503(chat_client, model, path, body):
    model.down = True
    r = await chat_client.post(f"/api/v1/chat/{path}", json={"candidate_id": "c", **body}, headers=_auth("tenant-A"))
    assert r.status_code == 503


# ─────────────────────────────────────────────────────────────────────────────
# Group 1 — CandidateChatAssistant unit tests
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_chat_returns_valid_response(assistant):
    result = await assistant.chat(
        candidate_id="cand-001",
        message="Hello, I have a question about my application.",
        tenant_id="tenant-test",
    )
    assert "response" in result
    assert result["candidate_id"] == "cand-001"
    assert "timestamp" in result
    assert "message_id" in result
    assert isinstance(result["response"], str)
    assert len(result["response"]) > 0


@pytest.mark.asyncio
async def test_chat_includes_candidate_context(assistant):
    result = await assistant.chat(
        candidate_id="cand-004",
        message="Tell me about my status.",
        candidate_context={
            "full_name": "Alice Smith",
            "status": "interviewing",
            "applied_jobs": ["job-1", "job-2"],
        },
        tenant_id="tenant-test",
    )
    assert result["candidate_id"] == "cand-004"
    assert "response" in result


@pytest.mark.asyncio
async def test_chat_forwards_conversation_history(assistant):
    history = [
        {"role": "user", "content": "Hi, I applied for a developer role."},
        {"role": "assistant", "content": "Thanks for reaching out! How can I help?"},
    ]
    result = await assistant.chat(
        candidate_id="cand-005",
        message="What's the next step?",
        conversation_history=history,
        tenant_id="tenant-test",
    )
    assert "response" in result
    assert result["candidate_id"] == "cand-005"


@pytest.mark.asyncio
async def test_answer_job_question_returns_response(assistant):
    result = await assistant.answer_job_question(
        candidate_id="cand-010",
        job_id="job-100",
        question="Is this position remote?",
        tenant_id="tenant-test",
    )
    assert "response" in result
    assert result["candidate_id"] == "cand-010"
    assert result.get("job_id") == "job-100"


@pytest.mark.asyncio
async def test_answer_job_question_with_job_context(assistant):
    result = await assistant.answer_job_question(
        candidate_id="cand-012",
        job_id="job-102",
        question="What technologies are used?",
        job_context={
            "title": "Senior Python Developer",
            "description": "Looking for a Python expert with FastAPI experience.",
            "location": "Berlin, Germany",
        },
        tenant_id="tenant-test",
    )
    assert "response" in result
    assert result.get("job_id") == "job-102"


@pytest.mark.asyncio
async def test_help_with_application_resume_step(assistant):
    result = await assistant.help_with_application(
        candidate_id="cand-020",
        job_id="job-200",
        step="resume",
        tenant_id="tenant-test",
    )
    assert "response" in result
    assert "guidance" in result
    assert "resume" in result["guidance"].lower()
    assert result.get("step") == "resume"


@pytest.mark.asyncio
async def test_help_with_application_interview_step(assistant):
    result = await assistant.help_with_application(
        candidate_id="cand-021",
        job_id="job-201",
        step="interview",
        tenant_id="tenant-test",
    )
    assert "guidance" in result
    assert "interview" in result["guidance"].lower() or "prepare" in result["guidance"].lower()


@pytest.mark.asyncio
async def test_help_with_application_unknown_step(assistant):
    result = await assistant.help_with_application(
        candidate_id="cand-022",
        job_id="job-202",
        step="onboarding_paperwork",
        tenant_id="tenant-test",
    )
    assert "guidance" in result
    assert "onboarding_paperwork" in result["guidance"] or "recruiter" in result["guidance"].lower()


# ─────────────────────────────────────────────────────────────────────────────
# Group 2 — HTTP endpoint integration tests
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_http_chat_returns_200(chat_client):
    r = await chat_client.post(
        "/api/v1/chat/candidate",
        json={
            "candidate_id": "cand-100",
            "message": "Hello, I need help with my application.",
        },
        headers=_auth("tenant-A"),
    )
    assert r.status_code == 200
    body = r.json()
    assert body["candidate_id"] == "cand-100"
    assert body["tenant_id"] == "tenant-A"
    assert "response" in body


@pytest.mark.asyncio
async def test_http_job_questions_returns_200(chat_client):
    r = await chat_client.post(
        "/api/v1/chat/candidate/job-questions",
        json={
            "candidate_id": "cand-101",
            "job_id": "job-300",
            "question": "Is this a remote position?",
        },
        headers=_auth("tenant-A"),
    )
    assert r.status_code == 200
    body = r.json()
    assert body["candidate_id"] == "cand-101"
    assert body.get("job_id") == "job-300"
    assert body["tenant_id"] == "tenant-A"


@pytest.mark.asyncio
async def test_http_application_help_returns_200(chat_client):
    r = await chat_client.post(
        "/api/v1/chat/candidate/application-help",
        json={
            "candidate_id": "cand-102",
            "job_id": "job-301",
            "step": "resume",
        },
        headers=_auth("tenant-A"),
    )
    assert r.status_code == 200
    body = r.json()
    assert body["candidate_id"] == "cand-102"
    assert body.get("step") == "resume"


@pytest.mark.asyncio
async def test_http_unauthenticated_returns_401(chat_client):
    r = await chat_client.post(
        "/api/v1/chat/candidate",
        json={
            "candidate_id": "cand-104",
            "message": "Hello",
        },
    )
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_http_tenant_isolation_history(chat_client):
    await chat_client.post(
        "/api/v1/chat/candidate",
        json={
            "candidate_id": "cand-iso",
            "message": "Hello from tenant A",
        },
        headers=_auth("tenant-A"),
    )
    r_b = await chat_client.get(
        "/api/v1/chat/candidate/history",
        params={"candidate_id": "cand-iso"},
        headers=_auth("tenant-B"),
    )
    assert r_b.status_code == 200
    body = r_b.json()
    assert body["tenant_id"] == "tenant-B"
    assert body["total"] == 0


@pytest.mark.asyncio
async def test_http_clear_history_empty(chat_client):
    r = await chat_client.delete(
        "/api/v1/chat/candidate/history",
        params={"candidate_id": "cand-nobody"},
        headers=_auth("tenant-A"),
    )
    assert r.status_code == 200
    body = r.json()
    assert body["cleared"] is True
    assert body["deleted_messages"] == 0


@pytest.mark.asyncio
async def test_http_chat_with_context_returns_200(chat_client):
    r = await chat_client.post(
        "/api/v1/chat/candidate",
        json={
            "candidate_id": "cand-ctx",
            "message": "What is my application status?",
            "candidate_context": {
                "full_name": "Bob Builder",
                "status": "screening",
                "applied_jobs": ["job-x"],
            },
        },
        headers=_auth("tenant-A"),
    )
    assert r.status_code == 200
    body = r.json()
    assert body["candidate_id"] == "cand-ctx"
    assert "response" in body


@pytest.mark.asyncio
async def test_http_chat_with_conversation_history(chat_client):
    r = await chat_client.post(
        "/api/v1/chat/candidate",
        json={
            "candidate_id": "cand-hist",
            "message": "And what about the benefits?",
            "conversation_history": [
                {"role": "user", "content": "Hi, I have a question."},
                {"role": "assistant", "content": "Sure, how can I help?"},
            ],
        },
        headers=_auth("tenant-A"),
    )
    assert r.status_code == 200
    body = r.json()
    assert body["candidate_id"] == "cand-hist"
