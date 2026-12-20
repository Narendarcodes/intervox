"""Background task spawned with spawn_task surfaces its exception in the log."""

import asyncio
import logging

from agent.tasks import spawn_task


def test_spawn_task_logs_exceptions(caplog):
    async def boom():
        raise ValueError("boom")

    async def main():
        spawn_task(boom())
        await asyncio.sleep(0.05)

    with caplog.at_level(logging.ERROR, logger="intervox.agent"):
        asyncio.run(main())
    assert "background task failed" in caplog.text
    assert "boom" in caplog.text
