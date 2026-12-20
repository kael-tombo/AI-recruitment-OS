"""Fail-closed guards: no mock AI, no host code execution, no cross-tenant access.

These tests protect the security gates added in the Phase 0 slice. They must
never be weakened to make an end-to-end flow pass.
"""
from __future__ import annotations

import os
import shutil

os.environ.setdefault("SECRET_KEY", "test-secret-key-that-is-at-least-32-chars-long!!")
os.environ.setdefault("ENCRYPTION_KEY", "test-encryption-key-that-is-at-least-32-chars!!")

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from shared.ai.llm_router import LLMRouter, LLMUnavailable, resolve_allow_mock
from shared.assessments.access import SessionAccessDenied, check_session_access
from shared.coding.sandbox import CodeSandbox, resolve_execution_enabled
from shared.core.security import create_access_token


# ── AI-001: production never returns mock completions ─────────────────────────


class _Settings:
    def __init__(self, *, production: bool, allow_mock: bool = True) -> None:
        self.is_production = production
        self.LLM_ALLOW_MOCK = allow_mock


def test_mock_is_off_by_default_without_opt_in():
    assert resolve_allow_mock(None, _Settings(production=False, allow_mock=False)) is False


def test_mock_requires_explicit_development_opt_in():
    assert resolve_allow_mock(None, _Settings(production=False, allow_mock=True)) is True


def test_mock_is_never_allowed_in_production():
    settings = _Settings(production=True, allow_mock=True)
    assert resolve_allow_mock(None, settings) is False
    assert resolve_allow_mock(True, settings) is False


class _FailingRouter(LLMRouter):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    async def _dispatch(self, *args, **kwargs):  # noqa: D401 - test stub
        raise LLMUnavailable("provider down")


@pytest.mark.asyncio
async def test_completion_raises_when_mock_disabled():
    router = _FailingRouter(allow_mock=False)
    with pytest.raises(LLMUnavailable):
        await router.complete([{"role": "user", "content": "hello"}], use_cache=False)


@pytest.mark.asyncio
async def test_mock_completion_is_marked_as_mock():
    router = _FailingRouter(allow_mock=True)
    response = await router.complete([{"role": "user", "content": "hello"}], use_cache=False)
    assert response.provider == "mock"
    assert '"mock": true' in response.content


@pytest.mark.asyncio
async def test_embedding_raises_when_mock_disabled():
    router = _FailingRouter(allow_mock=False)
    with pytest.raises(LLMUnavailable):
        await router.embed("hello")


# ── SEC-001: candidate code is not executed on the API host ───────────────────


def test_sandbox_disabled_by_default():
    result = CodeSandbox().execute("print(1)", "python", [{"input": "", "expected": "1"}])
    assert result["status"] == "unavailable"
    assert result["reason"] == "code_execution_disabled"
    assert result["passed_tests"] == 0


def test_sandbox_refuses_to_enable_in_production():
    class _Prod:
        is_production = True
        CODE_EXECUTION_ENABLED = True

    import shared.core.config as config_module

    original = config_module.get_settings
    config_module.get_settings = lambda: _Prod()
    try:
        assert resolve_execution_enabled(True) is False
    finally:
        config_module.get_settings = original


@pytest.mark.skipif(shutil.which("python3") is None, reason="python3 not on PATH")
def test_sandbox_executes_only_when_explicitly_enabled():
    result = CodeSandbox(enabled=True).execute(
        "print(2 + 3)", "python", [{"input": "", "expected": "5"}]
    )
    assert result["status"] == "passed"


# ── ASSESS-001: session access is tenant-scoped ───────────────────────────────


def _session(**overrides):
    session = {"id": "s1", "tenant_id": "tenant-a", "user_id": "user-a"}
    session.update(overrides)
    return session


def test_owner_can_access_own_session():
    assert check_session_access(_session(), tenant_id="tenant-a", user_id="user-a")


def test_cross_tenant_access_is_denied_and_marked_cross_tenant():
    with pytest.raises(SessionAccessDenied) as exc:
        check_session_access(_session(), tenant_id="tenant-b", user_id="user-b")
    assert exc.value.cross_tenant is True


def test_same_tenant_other_user_is_denied():
    with pytest.raises(SessionAccessDenied) as exc:
        check_session_access(_session(), tenant_id="tenant-a", user_id="user-b")
    assert exc.value.cross_tenant is False


def test_missing_session_is_denied():
    with pytest.raises(SessionAccessDenied):
        check_session_access(None, tenant_id="tenant-a", user_id="user-a")


# ── ASSESS-002: PPE reports failure honestly, and leaks nothing cross-tenant ──


def _token(tenant_id: str, user_id: str) -> dict[str, str]:
    token = create_access_token(
        {"sub": user_id, "email": f"{user_id}@example.com", "role": "candidate", "tenant_id": tenant_id}
    )
    return {"Authorization": f"Bearer {token}"}


async def _ppe_app_for(engine) -> FastAPI:
    from apps.ppe_service.main import router as ppe_router
    from shared.core.database import get_db_dependency

    sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    app = FastAPI()
    app.include_router(ppe_router, prefix="/api/v1/ppe")

    async def override_db():
        async with sessions() as session:
            yield session
            await session.commit()

    app.dependency_overrides[get_db_dependency] = override_db
    return app


async def _new_engine(path: str | None = None):
    from shared.core.models.assessment_session import AssessmentSession

    url = f"sqlite+aiosqlite:///{path}" if path else "sqlite+aiosqlite://"
    engine = create_async_engine(url, poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(
            lambda c: AssessmentSession.metadata.create_all(c, tables=[AssessmentSession.__table__])
        )
    return engine


@pytest_asyncio.fixture
async def ppe_app() -> FastAPI:
    engine = await _new_engine()
    yield await _ppe_app_for(engine)
    await engine.dispose()


@pytest.mark.asyncio
async def test_ppe_execute_returns_503_not_a_score(ppe_app: FastAPI):
    transport = ASGITransport(app=ppe_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = _token("tenant-a", "user-a")
        created = await client.post(
            "/api/v1/ppe/sessions",
            json={"problem_id": "p1", "language": "python"},
            headers=headers,
        )
        assert created.status_code == 200, created.text
        session_id = created.json()["id"]

        result = await client.post(
            f"/api/v1/ppe/sessions/{session_id}/execute",
            json={"code": "def two_sum(nums, target):\n    return []\n"},
            headers=headers,
        )
        assert result.status_code == 503
        assert result.json()["detail"]["code"] == "assessment_execution_unavailable"
        assert "tests_passed" not in result.json()


@pytest.mark.asyncio
async def test_ppe_cross_tenant_access_returns_404(ppe_app: FastAPI):
    transport = ASGITransport(app=ppe_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        created = await client.post(
            "/api/v1/ppe/sessions",
            json={"problem_id": "p1", "language": "python"},
            headers=_token("tenant-a", "user-a"),
        )
        session_id = created.json()["id"]

        response = await client.get(
            f"/api/v1/ppe/sessions/{session_id}",
            headers=_token("tenant-b", "user-b"),
        )
        assert response.status_code == 404
        assert session_id not in response.text


@pytest.mark.asyncio
async def test_ppe_session_survives_a_restart(tmp_path):
    """A new process on the same database finds the session and its hint count."""
    db_path = tmp_path / "assess.db"
    url = "sqlite+aiosqlite:///" + db_path.as_posix()

    first = await _new_engine(db_path.as_posix())
    async with AsyncClient(transport=ASGITransport(app=await _ppe_app_for(first)), base_url="http://test") as client:
        headers = _token("tenant-a", "user-a")
        created = await client.post(
            "/api/v1/ppe/sessions", json={"problem_id": "p1"}, headers=headers
        )
        session_id = created.json()["id"]
        hint = await client.post(f"/api/v1/ppe/sessions/{session_id}/hint", headers=headers)
        assert hint.status_code == 200
        assert hint.json()["hints_remaining"] == 2
    await first.dispose()

    second = create_async_engine(url)
    async with AsyncClient(transport=ASGITransport(app=await _ppe_app_for(second)), base_url="http://test") as client:
        response = await client.get(
            f"/api/v1/ppe/sessions/{session_id}", headers=_token("tenant-a", "user-a")
        )
        assert response.status_code == 200, response.text
        assert response.json()["hints_used"] == 1
    await second.dispose()


@pytest.mark.asyncio
async def test_production_without_a_mail_server_does_not_pretend_to_send(monkeypatch, capsys, caplog):
    from apps.mailing_service import main as mailing

    monkeypatch.setattr(mailing, "settings", mailing.settings.model_copy(update={"ENVIRONMENT": "production"}))
    record = await mailing.EmailService().send_email("a@example.com", "Reset", "<p>secret-link</p>", "secret-link")
    assert record["status"] == "failed"
    assert "secret-link" not in capsys.readouterr().out + caplog.text + str(record)
