"""Background catch-up for extractions whose webhook never arrived."""
from __future__ import annotations

import asyncio
import contextlib
import logging

from shared.brain.client import BrainClient
from shared.brain.config import get_brain_config
from shared.core.database import get_db_session
from shared.resume_intelligence.service import reconcile

logger = logging.getLogger("airos.resume_intelligence")
INTERVAL_SECONDS = 15


async def _loop() -> None:
    async with BrainClient(get_brain_config()) as client:
        while True:
            try:
                await reconcile(get_db_session, client)
            except Exception:
                logger.exception("resume.reconcile_pass_failed")
            await asyncio.sleep(INTERVAL_SECONDS)


def start_reconciler() -> asyncio.Task[None] | None:
    reason = get_brain_config().unavailable_reason()
    if reason:
        logger.info("Resume extraction is off: %s", reason)
        return None
    return asyncio.create_task(_loop(), name="resume-reconciler")


async def stop_reconciler(task: asyncio.Task[None] | None) -> None:
    if task is None:
        return
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task
