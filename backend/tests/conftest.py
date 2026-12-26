"""Shared pytest fixtures for AI-ROS backend tests."""

from __future__ import annotations

import os
os.environ.setdefault("SECRET_KEY", "test-secret-key-that-is-at-least-32-chars-long!!")
os.environ.setdefault("ENCRYPTION_KEY", "test-encryption-key-that-is-at-least-32-chars!!")

import asyncio
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel

from shared.core import database
from shared.core.config import Settings, get_settings
from shared.core.models.identity import User, UserRole, UserStatus
from shared.core.models.candidate import Candidate, CandidateStatus
from shared.core.models.webhook import Webhook, WebhookDelivery  # noqa: F401  (registers tables)
from shared.core.security import create_access_token


def pytest_collection_modifyitems(items):
    """Run every async test on one loop: the app's database pool is shared and belongs to a loop."""
    for item in items:
        if pytest_asyncio.is_async_test(item):
            item.add_marker(pytest.mark.asyncio(loop_scope="session"), append=False)


def pytest_configure(config):
    config.addinivalue_line("markers", "real_accounts: ask the database whether the account of a token still exists")


@pytest.fixture(autouse=True)
def _accounts_of_test_tokens_exist(request, monkeypatch):
    """Most tests sign tokens for people who are not in the database. Tests of that rule are marked."""
    from shared.tenants import access

    async def never_ended(_db, _user_id):
        return False

    if request.node.get_closest_marker("real_accounts") is None:
        monkeypatch.setattr(access, "account_ended", never_ended)


@pytest.fixture(autouse=True)
def _connections_per_loop(request, monkeypatch):
    """TestClient opens a new event loop for each request, and a pooled connection belongs to one loop."""
    if pytest_asyncio.is_async_test(request.node):
        return
    engine = create_async_engine(database.settings.DATABASE_URL, poolclass=NullPool)
    monkeypatch.setattr(database, "async_session_factory", async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False))


def _auth_headers(tenant_id: str = "default", role: str = "recruiter") -> dict[str, str]:
    token = create_access_token({
        "sub": "test-user",
        "email": "test@test.com",
        "role": role,
        "tenant_id": tenant_id,
    })
    return {"Authorization": f"Bearer {token}"}


TEST_TENANT_ID = str(uuid4())


@pytest_asyncio.fixture(scope="function")
async def db_engine():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(db_engine) -> AsyncGenerator[AsyncSession, None]:
    session_factory = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def client(db_engine) -> AsyncGenerator[AsyncClient, None]:
    from apps.api_gateway.main import create_app

    app = create_app()

    session_factory = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_settings] = lambda: Settings(
        SECRET_KEY="test-secret-key-that-is-at-least-32-chars-long!!",
        ENCRYPTION_KEY="test-encryption-key-that-is-at-least-32-chars!!",
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        DEBUG=False,
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test", headers=_auth_headers()) as ac:
        yield ac


@pytest.fixture
def test_tenant_id() -> str:
    return TEST_TENANT_ID


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession, test_tenant_id: str) -> User:
    from shared.core.security import hash_password

    user = User(
        id=str(uuid4()),
        tenant_id=test_tenant_id,
        email="test@example.com",
        full_name="Test User",
        hashed_password=hash_password("TestPassword123!"),
        role=UserRole.RECRUITER,
        status=UserStatus.ACTIVE,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_candidate(db_session: AsyncSession, test_tenant_id: str) -> Candidate:
    candidate = Candidate(
        id=str(uuid4()),
        tenant_id=test_tenant_id,
        email="candidate@example.com",
        full_name="Jane Doe",
        status=CandidateStatus.NEW,
    )
    db_session.add(candidate)
    await db_session.commit()
    await db_session.refresh(candidate)
    return candidate


@pytest.fixture
def mock_redis() -> MagicMock:
    redis_mock = MagicMock()
    redis_mock.get = AsyncMock(return_value=None)
    redis_mock.set = AsyncMock(return_value=True)
    redis_mock.delete = AsyncMock(return_value=True)
    redis_mock.exists = AsyncMock(return_value=False)
    redis_mock.expire = AsyncMock(return_value=True)
    redis_mock.ttl = AsyncMock(return_value=-1)
    return redis_mock


@pytest.fixture
def mock_kafka_producer() -> MagicMock:
    producer = MagicMock()
    producer.send = AsyncMock(return_value=MagicMock())
    producer.start = AsyncMock()
    producer.stop = AsyncMock()
    producer.flush = AsyncMock()
    return producer


@pytest.fixture(autouse=True)
def _fresh_rate_limits():
    """Every test shares one client address, so limits must not leak between tests."""
    from shared.core import ratelimit
    from shared.middleware import rate_limit

    for module in (ratelimit, rate_limit):
        for value in vars(module).values():
            if isinstance(value, module.RateLimiter) and isinstance(value._backend, module._InMemoryBackend):
                value._backend._buckets.clear()


@pytest.fixture(scope="module", autouse=True)
def _restore_shared_state():
    """``main.app`` and the environment are shared by every file; hand them on unchanged."""
    import sys

    environ = dict(os.environ)
    yield
    main = sys.modules.get("main")
    if main is not None:
        main.app.dependency_overrides.clear()
    os.environ.clear()
    os.environ.update(environ)
    get_settings.cache_clear()
