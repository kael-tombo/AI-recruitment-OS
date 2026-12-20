"""GraphQL API router — Strawberry GraphQL endpoint for AI-ROS."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from typing import Any

import strawberry
from fastapi import HTTPException, Request
from strawberry.fastapi import GraphQLRouter

from apps.graphql_api.queries import Query
from apps.graphql_api.mutations import Mutation
from shared.core.database import async_session_factory
from shared.core.security import decode_token

schema = strawberry.Schema(query=Query, mutation=Mutation)


def _extract_auth(request: Request) -> tuple[str, str]:
    authorization = request.headers.get("authorization", "")
    payload = decode_token(authorization[7:]) if authorization.startswith("Bearer ") else None

    if not payload or payload.get("type") != "access" or not payload.get("tenant_id"):
        raise HTTPException(status_code=401, detail="Authentication required")
    return payload["sub"], payload["tenant_id"]


def make_context_getter(session_factory: Callable | None = None):
    async def context_getter(request: Request) -> AsyncIterator[dict[str, Any]]:
        user_id, tenant_id = _extract_auth(request)
        # FastAPI resumes this after the response, which gives the connection back.
        # Mutations commit their own work.
        async with (session_factory or async_session_factory)() as db:
            # Fields of one query are resolved at the same time, but a session
            # can run only one statement at a time.
            lock, run = asyncio.Lock(), db.execute

            async def execute(*args: Any, **kwargs: Any) -> Any:
                async with lock:
                    return await run(*args, **kwargs)

            db.execute = execute
            yield {"db": db, "tenant_id": tenant_id, "user_id": user_id, "request": request}

    return context_getter


router = GraphQLRouter(
    schema,
    path="/graphql",
    context_getter=make_context_getter(),
)
