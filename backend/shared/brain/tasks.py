"""One AIROS row, one CENTRAL-BRAIN run, whatever the AI work is.

Order matters. The intent is committed before CENTRAL-BRAIN is called, with the
row id in the idempotency key. A crash, a timeout or a lost reply then leaves a
``queued`` row that can be sent again and always maps to one run.
"""
from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from pydantic import ValidationError
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.brain.client import BrainClient
from shared.brain.contracts import AgentDefinition, RunView, WorkflowDefinition
from shared.brain.errors import BrainConflict, BrainHeld, BrainRejected, BrainUnavailable
from shared.core.models.resume_intelligence import ACTIVE_EXTRACTION as ACTIVE
from shared.core.models.resume_intelligence import ExtractionStatus as TaskStatus

logger = logging.getLogger("airos.brain.tasks")

RECHECK_AFTER = timedelta(seconds=2)
# A shorter pause is an ordinary retry, not worth telling a person about.
LONG_WAIT = timedelta(seconds=30)
# The platform gets no user identifier, only which system asked.
ACTOR = "airos"
SessionFactory = Callable[[], AbstractAsyncContextManager[AsyncSession]]


@dataclass(frozen=True)
class TaskKind:
    """``model`` needs: id, tenant_id, status, error, brain_run_id, input_tokens,
    output_tokens, cost_usd, last_checked_at, waiting_until, created_at and finished_at."""

    name: str
    model: type[Any]
    agent: AgentDefinition
    workflow: WorkflowDefinition
    step_id: str
    gone: str
    #: What the platform receives, or None when the subject was deleted.
    read_input: Callable[[AsyncSession, Any], Awaitable[dict[str, Any] | None]]
    #: Validates and stores the output. False when the subject was deleted. A
    #: ValueError (pydantic's included) discards the whole result.
    store_output: Callable[[AsyncSession, Any, Any], Awaitable[bool]]

    def idempotency_key(self, task: Any) -> str:
        return f"{self.name}:{task.id}"


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def finish(task: Any, status: TaskStatus, error: str | None = None) -> None:
    task.status = status.value
    task.error = error
    task.waiting_until = None
    task.finished_at = now()


def _postponed_until(run: RunView) -> datetime | None:
    """When the platform goes on, if every step it could take now is put off for long."""
    if any(s.status == "running" for s in run.steps):
        return None
    times = [s.available_at for s in run.steps if s.status == "ready" and s.available_at]
    if not times:
        return None
    first = min(t.astimezone(timezone.utc).replace(tzinfo=None) if t.tzinfo else t for t in times)
    return first if first - now() > LONG_WAIT else None


def due_for_check(task: Any, after: timedelta = RECHECK_AFTER) -> bool:
    if task.status not in ACTIVE:
        return False
    return task.last_checked_at is None or now() - task.last_checked_at >= after


async def _locked(session: AsyncSession, kind: TaskKind, task_id: str) -> Any | None:
    """Lock the row so a webhook, a poll and the reconciler take turns."""
    stmt = select(kind.model).where(kind.model.id == task_id)
    stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return (await session.execute(stmt)).scalar_one_or_none()


async def _submit(session: AsyncSession, client: BrainClient, kind: TaskKind, task: Any) -> None:
    data = await kind.read_input(session, task)
    if data is None:
        finish(task, TaskStatus.CANCELLED, kind.gone)
        return
    await client.register_agent(kind.agent)
    await client.register_workflow(kind.workflow)
    run = await client.start_run(
        workflow=kind.workflow,
        tenant=task.tenant_id,
        input={**data, "correlationId": task.id},
        idempotency_key=kind.idempotency_key(task),
    )
    task.brain_run_id = run.id
    task.status = TaskStatus.RUNNING.value
    task.error = None


async def _apply_run(session: AsyncSession, kind: TaskKind, task: Any, run: RunView) -> None:
    if run.tenant != task.tenant_id:
        finish(task, TaskStatus.FAILED, "The run belongs to another tenant; its result was discarded.")
        logger.error("brain.tenant_mismatch kind=%s task=%s run=%s", kind.name, task.id, run.id)
        return
    if not run.finished:
        task.error = None  # the platform answered, so an older outage is over
        task.waiting_until = _postponed_until(run)
        return
    task.input_tokens = run.usage.input_tokens
    task.output_tokens = run.usage.output_tokens
    task.cost_usd = run.usage.cost_usd
    if run.status == "cancelled":
        finish(task, TaskStatus.CANCELLED, run.error)
        return
    step = run.step(kind.step_id)
    if run.status != "succeeded" or step is None:
        finish(task, TaskStatus.FAILED, run.error or (step.error if step else None) or "The run failed.")
        return
    try:
        stored = await kind.store_output(session, task, step.output)
    except ValueError as exc:
        finish(task, TaskStatus.FAILED, "The result did not match the expected format and was discarded.")
        errors = exc.error_count() if isinstance(exc, ValidationError) else 1
        logger.warning("brain.invalid_output kind=%s task=%s errors=%d", kind.name, task.id, errors)
        return
    if stored:
        finish(task, TaskStatus.SUCCEEDED)
    else:
        finish(task, TaskStatus.CANCELLED, kind.gone)


async def advance(session: AsyncSession, client: BrainClient, kind: TaskKind, task_id: str) -> Any | None:
    """Move one task forward from the platform's current state, then commit."""
    task = await _locked(session, kind, task_id)
    if task is None or task.status not in ACTIVE:
        await session.commit()
        return task
    if task.brain_run_id is None and task.last_checked_at is None:
        # Written before the first call, so a deletion after a crash still knows
        # that a run may exist on the platform.
        task.last_checked_at = now()
        await session.commit()
        task = await _locked(session, kind, task_id)
        if task is None or task.status not in ACTIVE:
            await session.commit()
            return task
    task.last_checked_at = now()
    try:
        if task.brain_run_id is None:
            await _submit(session, client, kind, task)
        else:
            await _apply_run(session, kind, task, await client.get_run(task.brain_run_id))
    except (BrainUnavailable, BrainHeld) as exc:
        # The outcome is unknown or delayed, so keep the row active and say why.
        task.error = str(exc)
        task.waiting_until = None
    except BrainConflict:
        finish(task, TaskStatus.FAILED, "The workflow version conflicts with the one on CENTRAL-BRAIN.")
        logger.error("brain.definition_conflict workflow=%s v%s", kind.workflow.id, kind.workflow.version)
    except BrainRejected as exc:
        finish(task, TaskStatus.FAILED, f"CENTRAL-BRAIN refused the request: {exc}")
    await session.commit()
    return task


async def cancel(session: AsyncSession, client: BrainClient | None, kind: TaskKind, task_id: str, *, by: str) -> Any | None:
    """``by`` names a role, such as "the document owner". It is sent to the platform."""
    task = await _locked(session, kind, task_id)
    if task is None or task.status not in ACTIVE:
        await session.commit()
        return task
    if task.brain_run_id:
        if client is None:
            raise BrainUnavailable("The run cannot be cancelled while CENTRAL-BRAIN is unavailable.")
        run = await client.cancel_run(task.brain_run_id, actor=ACTOR, reason=f"Cancelled by {by}")
        if run.status == "succeeded":  # it finished first; keep the real outcome
            await _apply_run(session, kind, task, run)
            await session.commit()
            return task
    finish(task, TaskStatus.CANCELLED, f"Cancelled by {by}.")
    await session.commit()
    return task


async def reconcile(
    session_factory: SessionFactory, client: BrainClient, kind: TaskKind, *, after: timedelta = RECHECK_AFTER, limit: int = 50
) -> int:
    """Catch up after missed webhooks, restarts and outages. Safe on many workers."""
    model = kind.model
    async with session_factory() as session:
        stmt = (
            select(model.id)
            .where(model.status.in_(ACTIVE), or_(model.last_checked_at.is_(None), model.last_checked_at < now() - after))
            .order_by(model.created_at)
            .limit(limit)
        )
        ids = list((await session.execute(stmt)).scalars())
    for task_id in ids:
        try:
            async with session_factory() as session:
                await advance(session, client, kind, task_id)
        except Exception:
            logger.exception("brain.reconcile_failed kind=%s task=%s", kind.name, task_id)
    return len(ids)
