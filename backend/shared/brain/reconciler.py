"""Background catch-up for runs whose webhook never arrived."""
from __future__ import annotations

import asyncio
import contextlib
import logging

from shared.brain.client import BrainClient
from shared.brain.config import get_brain_config
from shared.brain.kinds import KINDS
from shared.brain.tasks import reconcile
from shared.core.database import get_db_session

logger = logging.getLogger("airos.brain")
INTERVAL_SECONDS = 15


async def _loop() -> None:
    async with BrainClient(get_brain_config()) as client:
        while True:
            for kind in KINDS:
                try:
                    await reconcile(get_db_session, client, kind)
                except Exception:
                    logger.exception("brain.reconcile_pass_failed kind=%s", kind.name)
            await asyncio.sleep(INTERVAL_SECONDS)


def start_reconciler() -> asyncio.Task[None] | None:
    reason = get_brain_config().unavailable_reason()
    if reason:
        logger.info("AI work is off: %s", reason)
        return None
    return asyncio.create_task(_loop(), name="brain-reconciler")


async def stop_reconciler(task: asyncio.Task[None] | None) -> None:
    if task is None:
        return
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task
