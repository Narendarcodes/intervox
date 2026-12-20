"""Poll eval_jobs and run the pipeline (AC-7.6). Run: python -m app.eval.poll

One row at a time, claimed with `for update skip locked` so two pollers never score the
same interview twice. The retry policy is `worker.run_job`; this module only owns the
job row and the claim.
"""

import asyncio
import logging
import os

from sqlalchemy import text

from app.eval.pipeline import evaluate_interview
from app.eval.worker import MAX_ATTEMPTS, run_job

log = logging.getLogger("intervox.eval")

_CLAIM = text(
    "update eval_jobs set status = 'running', updated_at = now()"
    " where id = (select id from eval_jobs where status = 'queued'"
    "   order by id for update skip locked limit 1) returning id, interview_id, status, attempts"
)


class JobRow:
    """The eval_jobs row the worker mutates, written through to Postgres."""

    def __init__(self, session, row):
        self.session = session
        self.id = row.id
        self.interview_id = row.interview_id
        self.status = row.status
        self.attempts = row.attempts
        self.last_error = None

    async def record_attempt(self, error: str | None) -> None:
        self.attempts += 1
        self.last_error = error
        await self.session.execute(
            text(
                "update eval_jobs set attempts = :a, last_error = cast(:e as text),"
                " status = case when cast(:e as text) is null then 'done' else 'queued' end,"
                " updated_at = now() where id = :id"
            ),
            {"a": self.attempts, "e": error, "id": self.id},
        )
        await self.session.commit()
        if error is None:
            self.status = "done"

    async def fail(self, error: str) -> None:
        self.status = "failed"
        self.last_error = error
        await self.session.execute(
            text(
                "update eval_jobs set status = 'failed', last_error = cast(:e as text),"
                " attempts = greatest(attempts, :a), updated_at = now() where id = :id"
            ),
            {"e": error, "a": MAX_ATTEMPTS, "id": self.id},
        )
        await self.session.commit()


async def poll_once(session, *, call=None) -> bool:
    """Claim and process one job. Returns True if a job was processed."""
    row = (await session.execute(_CLAIM)).first()
    await session.commit()
    if row is None:
        return False

    job = JobRow(session, row)

    async def evaluate(interview_id):
        return await evaluate_interview(session, interview_id, call=call)

    result = await run_job(job.interview_id, job, evaluate=evaluate)
    if result is None:
        log.warning("eval job %s failed: %s", job.id, job.last_error)
    else:
        log.info("eval job %s scored interview %s", job.id, job.interview_id)
    return True


async def main(interval_s: float = 5.0, once: bool = False) -> None:
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
    from sqlalchemy.pool import NullPool

    from app.db import database_url

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    engine = create_async_engine(database_url(), poolclass=NullPool)
    try:
        while True:
            async with AsyncSession(engine, expire_on_commit=False) as session:
                try:
                    processed = await poll_once(session)
                except Exception:
                    log.exception("poll failed; retrying")
                    processed = False
            if once:
                return
            if not processed:
                await asyncio.sleep(interval_s)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main(once=os.environ.get("EVAL_ONCE") == "1"))
