"""store.py against the real PG16 (:55432). Skips without DATABASE_URL."""

import json
import os
import pathlib
import subprocess
import uuid

import pytest

from agent.store import Store, dsn, room_interview_id

URL = os.environ.get("DATABASE_URL", "")
pytestmark = pytest.mark.skipif(not URL, reason="needs DATABASE_URL (PG16)")
API = pathlib.Path(__file__).resolve().parents[2] / "api"


def test_room_name_parsing():
    u = uuid.uuid4()
    assert room_interview_id(f"iv-{u}") == u
    assert room_interview_id("iv-nope") is None
    assert room_interview_id(str(u)) is None


@pytest.fixture(scope="module")
def migrated():
    subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"], cwd=API, check=True, capture_output=True
    )


@pytest.fixture
async def store(migrated):
    asyncpg = pytest.importorskip("asyncpg")
    pool = await asyncpg.create_pool(dsn(URL), min_size=1, max_size=2)
    rid, iid = uuid.uuid4(), uuid.uuid4()
    await pool.execute(
        "INSERT INTO roles (id, title, jd, criteria, questions, duration_s)"
        " VALUES ($1, 'Backend', 'jd', '[]', $2, 600)",
        rid,
        json.dumps([{"id": "q1", "text": "Tell me about X."}]),
    )
    await pool.execute(
        "INSERT INTO interviews (id, role_id, candidate_name, invite_token, status, state,"
        " consent_at) VALUES ($1, $2, 'Asha', $3, 'consented', $4, now())",
        iid,
        rid,
        uuid.uuid4().hex,
        json.dumps({"invite_expires_at": "2026-12-26T00:00:00Z"}),
    )
    yield Store(pool, iid)
    for t in ("eval_jobs", "session_events", "turns"):
        await pool.execute(f"DELETE FROM {t} WHERE interview_id = $1", iid)
    await pool.execute("DELETE FROM interviews WHERE id = $1", iid)
    await pool.execute("DELETE FROM roles WHERE id = $1", rid)
    await pool.close()


async def test_load_and_checkpoint_keeps_api_keys(store):
    d = await store.load()
    assert d["consent_at"] is not None and d["checkpoint"] is None
    assert d["questions"][0]["id"] == "q1"
    await store.checkpoint({"v": 1, "phase": "asking", "q_index": 0})
    d = await store.load()
    assert d["checkpoint"]["phase"] == "asking" and d["status"] == "live"
    assert d["state"]["invite_expires_at"].startswith("2026-12-26")


async def test_turns_get_sequential_seq(store):
    a = await store.append_turn("agent", 0, "Tell me about X.")
    b = await store.append_turn("candidate", 0, "I built X.")
    c = await store.append_turn("agent", 0, "Why a qu", interrupted=True)
    rows = await store.pool.fetch(
        "SELECT seq, speaker, interrupted FROM turns WHERE id = ANY($1) ORDER BY seq", [a, b, c]
    )
    assert [(r[0], r[1], r[2]) for r in rows] == [
        (1, "agent", False),
        (2, "candidate", False),
        (3, "agent", True),
    ]


async def test_events_and_finish_enqueue_eval(store):
    await store.log_event("strike_tab_hidden")
    await store.log_event("checkpoint_failed", "OSError")  # not a schema kind -> error
    await store.finish("ended_integrity")
    st = await store.pool.fetchrow(
        "SELECT status, end_reason FROM interviews WHERE id=$1", store.id
    )
    assert tuple(st) == ("completed", "ended_integrity")
    assert (
        await store.pool.fetchval("SELECT count(*) FROM eval_jobs WHERE interview_id=$1", store.id)
        == 1
    )
    kinds = await store.pool.fetch(
        "SELECT kind, detail FROM session_events WHERE interview_id=$1 ORDER BY id", store.id
    )
    assert [k[0] for k in kinds] == ["strike_tab_hidden", "error"]
    assert "checkpoint_failed:OSError" in kinds[1][1]


async def test_abandoned_is_not_evaluated(store):
    await store.finish("abandoned")
    assert (
        await store.pool.fetchval("SELECT count(*) FROM eval_jobs WHERE interview_id=$1", store.id)
        == 0
    )


async def test_unknown_interview_loads_none(store):
    assert await Store(store.pool, uuid.uuid4()).load() is None


async def test_write_metrics_row_once_per_turn(store):
    tid = await store.append_turn("candidate", 0, "I used Kafka.")
    row = {"turn_id": tid, "eou_ms": 600, "llm_ttft_ms": 530, "tts_ttfb_ms": 810, "e2e_ms": 1940}
    await store.write_metrics(row)
    await store.write_metrics({**row, "e2e_ms": 1})  # a replay never overwrites
    got = await store.pool.fetchrow("SELECT * FROM turn_metrics WHERE turn_id = $1", tid)
    assert (got["e2e_ms"], got["eou_ms"], got["words"]) == (1940, 600, None)


async def test_concurrent_appends_get_unique_seqs(store):
    """Regression: two appends racing each other both read max(seq) and the second
    violated turns_interview_seq_key, killing the answer silently. The interview-row
    lock in append_turn serializes them."""
    import asyncio

    await asyncio.gather(*[store.append_turn("candidate", 0, f"answer {i}") for i in range(20)])
    rows = await store.pool.fetch(
        "SELECT seq FROM turns WHERE interview_id = $1 ORDER BY seq", store.id
    )
    assert [r["seq"] for r in rows] == list(range(1, 21))
