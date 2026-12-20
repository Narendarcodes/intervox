"""Background-task spawning that surfaces failures instead of swallowing them.

Fire-and-forget tasks used to die with only "Task exception was never retrieved"
in the log, which hid a lost-answer crash during a live interview.
"""

import asyncio
import logging

log = logging.getLogger("intervox.agent")


def log_task_exception(t: asyncio.Task) -> None:
    if t.cancelled():
        return
    exc = t.exception()
    if exc is not None:
        log.error("background task failed: %s: %s", type(exc).__name__, exc)


def spawn_task(coro) -> asyncio.Task:
    t = asyncio.get_running_loop().create_task(coro)
    t.add_done_callback(log_task_exception)
    return t
