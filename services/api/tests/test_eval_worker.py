"""AC-7.6: the worker retries three times, then marks the job failed. AC-7.4 on failures.

No database: the job store is a fake, so this pins the retry contract only.
"""

import pytest

pytestmark = pytest.mark.asyncio

from app.eval.worker import MAX_ATTEMPTS, run_job


class FakeJobs:
    """Stand-in for the eval_jobs table: record_attempt writes one attempt, fail is final."""

    def __init__(self, fail_times: int = 0):
        self.fail_times = fail_times
        self.attempts = 0
        self.status = "queued"
        self.last_error = None

    async def record_attempt(self, error: str | None) -> None:
        self.attempts += 1
        if error is not None:
            self.last_error = error
        else:
            self.status = "done"
            self.last_error = None

    async def fail(self, error: str) -> None:
        self.status = "failed"
        self.last_error = error


def _flaky(fail_times: int):
    calls = {"n": 0}

    async def evaluate(_interview_id):
        calls["n"] += 1
        if calls["n"] <= fail_times:
            raise RuntimeError("mistral http 503")
        return {"ok": True}

    evaluate.calls = calls
    return evaluate


async def test_success_marks_job_done_on_first_attempt():
    jobs = FakeJobs()
    out = await run_job("iv-1", jobs, evaluate=_flaky(0))
    assert out == {"ok": True}
    assert jobs.status == "done" and jobs.attempts == 1 and jobs.last_error is None


async def test_two_failures_then_success_marks_done():
    jobs = FakeJobs()
    out = await run_job("iv-1", jobs, evaluate=_flaky(2))
    assert out == {"ok": True}
    assert jobs.status == "done" and jobs.attempts == 3


async def test_three_failures_marks_job_failed_and_keeps_the_error():
    jobs = FakeJobs()
    out = await run_job("iv-1", jobs, evaluate=_flaky(99))
    assert out is None
    assert jobs.status == "failed"
    assert jobs.attempts == MAX_ATTEMPTS
    assert "mistral http 503" in (jobs.last_error or "")


async def test_failed_job_is_never_silently_zeroed():
    """A-7.4: an LLM outage fails the job visibly; it must not write a zero score."""
    jobs = FakeJobs()
    written = []
    await run_job("iv-1", jobs, evaluate=_flaky(99), on_failure=written.append)
    assert jobs.status == "failed"
    assert written and "mistral" in written[0]


async def test_a_job_already_failed_is_not_retried():
    jobs = FakeJobs()
    jobs.status = "failed"
    jobs.attempts = MAX_ATTEMPTS
    evaluate = _flaky(0)
    out = await run_job("iv-1", jobs, evaluate=evaluate)
    assert out is None and evaluate.calls["n"] == 0


async def test_error_message_never_carries_the_api_key():
    async def boom(_id):
        raise RuntimeError("mistral http 401 for key sk-secret-123")

    jobs = FakeJobs()
    await run_job("iv-1", jobs, evaluate=boom)
    assert "sk-secret-123" not in (jobs.last_error or "")


async def test_non_retryable_error_fails_immediately():
    async def bad_schema(_id):
        raise ValueError("model returned no scores")

    jobs = FakeJobs()
    out = await run_job("iv-1", jobs, evaluate=bad_schema, retry_on=(RuntimeError,))
    assert out is None and jobs.status == "failed" and jobs.attempts == 1
