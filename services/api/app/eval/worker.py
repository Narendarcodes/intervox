"""eval_jobs worker (AC-7.6, A-7.4).

A job is tried at most `MAX_ATTEMPTS` times. A retryable error leaves the job queued
for the next poll; a non-retryable one (a bad model reply, a schema failure) fails it
at once. Either way the failure is recorded, never turned into a silent zero score.

Error text is redacted before it is stored: provider messages can echo a key.
Async, because both the LLM call and the job row writes are.
"""

import re

MAX_ATTEMPTS = 3

_RETRYABLE = (RuntimeError, TimeoutError, OSError, ConnectionError)
# Anything that is not a retryable provider error is a defect in our own code or the
# model's schema: retrying cannot help, so the job fails on the spot.
_NOT_RETRYABLE = (ValueError, TypeError, KeyError, LookupError)
_REDACT = re.compile(r"(sk-[A-Za-z0-9_\-]{8,}|Bearer\s+[A-Za-z0-9._\-]+)")


def redact(message: str) -> str:
    return _REDACT.sub("[redacted]", message)


async def run_job(interview_id, jobs, *, evaluate, on_failure=None, retry_on=_RETRYABLE):
    """Run one job to completion or exhaustion. Returns the result, or None on failure.

    `jobs` is the job row: `status`, `attempts`, and two writers, `record_attempt`
    (one attempt that may be retried) and `fail` (final). `attempts` counts attempts
    made, so a non-retryable failure leaves it at the one attempt it consumed.
    """
    if jobs.status in ("failed", "done"):
        return None

    while jobs.attempts < MAX_ATTEMPTS:
        try:
            result = await evaluate(interview_id)
        except retry_on as exc:  # the retry loop is the point
            message = redact(str(exc) or type(exc).__name__)
            await jobs.record_attempt(message)
            if jobs.attempts >= MAX_ATTEMPTS:
                await jobs.fail(message)
                if on_failure is not None:
                    await _maybe_await(on_failure(message))
                return None
            continue
        except _NOT_RETRYABLE as exc:
            # not retryable: fail now rather than spend two more LLM calls
            message = redact(str(exc) or type(exc).__name__)
            await jobs.record_attempt(message)
            await jobs.fail(message)
            if on_failure is not None:
                await _maybe_await(on_failure(message))
            return None
        await jobs.record_attempt(None)
        return result

    return None


async def _maybe_await(value):
    if hasattr(value, "__await__"):
        return await value
    return value
