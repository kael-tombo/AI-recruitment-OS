"""Async client for the CENTRAL-BRAIN product API.

Retries cover only what is safe to repeat: reads, immutable registrations and
run submission, which the platform deduplicates by ``Idempotency-Key``.
"""
from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncIterator
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from shared.brain.config import BrainConfig
from shared.brain.contracts import (
    AgentDefinition,
    ProjectView,
    RunBudget,
    RunEvent,
    RunView,
    WorkflowDefinition,
)
from shared.brain.errors import BrainConflict, BrainError, BrainHeld, BrainRejected, BrainUnavailable

logger = logging.getLogger("airos.brain")

_RETRIES = 2
_BACKOFF_SECONDS = 0.25


def _error_for(response: httpx.Response) -> BrainError:
    try:
        body = response.json()
    except ValueError:
        body = {}
    message = body.get("error") if isinstance(body, dict) else None
    details = body.get("details") if isinstance(body, dict) else None
    text = message or f"CENTRAL-BRAIN returned {response.status_code}."
    kind: type[BrainError] = BrainRejected
    if response.status_code == 409:
        kind = BrainConflict
    elif response.status_code == 423:
        kind = BrainHeld
    elif response.status_code in {408, 429} or response.status_code >= 500:
        kind = BrainUnavailable
    return kind(text, status=response.status_code, details=details)


_Model = TypeVar("_Model", bound=BaseModel)


def _parse(model: type[_Model], data: Any) -> _Model:
    """A reply AIROS cannot read says nothing about the run, so it can be retried."""
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        raise BrainUnavailable(f"CENTRAL-BRAIN sent a {model.__name__} that AIROS cannot read.") from exc


class BrainClient:
    """Use as an async context manager, or call :meth:`aclose`."""

    def __init__(self, config: BrainConfig, *, transport: httpx.AsyncBaseTransport | None = None) -> None:
        config.require_available()
        self._http = httpx.AsyncClient(
            base_url=config.base_url,
            headers={"authorization": f"Bearer {config.api_key}"},
            timeout=config.timeout_seconds,
            # A redirect would resend the project key to wherever it points.
            follow_redirects=False,
            transport=transport,
        )

    async def __aenter__(self) -> BrainClient:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        await self._http.aclose()

    async def _call(
        self,
        method: str,
        path: str,
        *,
        body: Any = None,
        headers: dict[str, str] | None = None,
        retry: bool = True,
    ) -> Any:
        for attempt in range(_RETRIES + 1):
            try:
                response = await self._http.request(method, path, json=body, headers=headers)
                if response.is_success:
                    return response.json() if response.content else None
                error = _error_for(response)
            except httpx.HTTPError as exc:
                error = BrainUnavailable(f"CENTRAL-BRAIN could not be reached ({type(exc).__name__}).")
            except ValueError as exc:
                raise BrainUnavailable("CENTRAL-BRAIN sent a response that is not JSON.") from exc
            if not (retry and isinstance(error, BrainUnavailable)) or attempt == _RETRIES:
                logger.warning("brain.call_failed method=%s path=%s status=%s", method, path, error.status)
                raise error
            await asyncio.sleep(_BACKOFF_SECONDS * 2**attempt)
        raise AssertionError("unreachable")

    async def ready(self) -> bool:
        try:
            return (await self._http.get("/ready")).is_success
        except httpx.HTTPError:
            return False

    async def get_project(self) -> ProjectView:
        return _parse(ProjectView, await self._call("GET", "/v1/project"))

    async def register_agent(self, definition: AgentDefinition) -> None:
        body = definition.model_dump(mode="json", by_alias=True, exclude_none=True)
        await self._call("PUT", f"/v1/agents/{definition.id}/versions/{definition.version}", body=body)

    async def register_workflow(self, definition: WorkflowDefinition) -> None:
        body = definition.model_dump(mode="json", by_alias=True, exclude_none=True)
        await self._call("PUT", f"/v1/workflows/{definition.id}/versions/{definition.version}", body=body)

    async def start_run(
        self,
        *,
        workflow: WorkflowDefinition,
        tenant: str,
        input: dict[str, Any],  # noqa: A002 - the contract's name
        idempotency_key: str,
        budget: RunBudget | None = None,
        attended: bool = True,
    ) -> RunView:
        body: dict[str, Any] = {
            "workflow": {"id": workflow.id, "version": workflow.version},
            "tenant": tenant,
            "input": input,
            "attended": attended,
        }
        if budget is not None:
            body["budget"] = budget.model_dump(exclude_none=True)
        data = await self._call("POST", "/v1/runs", body=body, headers={"idempotency-key": idempotency_key})
        return _parse(RunView, data)

    async def get_run(self, run_id: str) -> RunView:
        return _parse(RunView, await self._call("GET", f"/v1/runs/{run_id}"))

    async def cancel_run(self, run_id: str, *, actor: str, reason: str) -> RunView:
        data = await self._call("POST", f"/v1/runs/{run_id}/cancel", body={"actor": actor, "reason": reason})
        return _parse(RunView, data)

    async def list_events(self, run_id: str, after: str = "0") -> list[RunEvent]:
        data = await self._call("GET", f"/v1/runs/{run_id}/events?after={after}")
        return [RunEvent.model_validate(e) for e in data["events"]]

    async def stream_events(self, run_id: str, after: str = "0") -> AsyncIterator[RunEvent]:
        """Progress events until the run ends. Not a token stream."""
        headers = {"accept": "text/event-stream", "last-event-id": after}
        try:
            async with self._http.stream("GET", f"/v1/runs/{run_id}/events", headers=headers) as response:
                if not response.is_success:
                    await response.aread()
                    raise _error_for(response)
                async for line in response.aiter_lines():
                    if line.startswith("data:"):
                        yield RunEvent.model_validate(json.loads(line[5:]))
        except httpx.HTTPError as exc:
            raise BrainUnavailable(f"The event stream was interrupted ({type(exc).__name__}).") from exc

    async def usage(self) -> dict[str, Any]:
        return await self._call("GET", "/v1/usage")
