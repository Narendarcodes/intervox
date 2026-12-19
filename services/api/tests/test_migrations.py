"""Runs the Alembic migrations against a real Postgres (DATABASE_URL); skipped without one.

The DATABASE_URL database is disposable: these tests downgrade it to base.
"""

import asyncio
import os
import pathlib
import re
import uuid

import pytest
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import command

pytestmark = pytest.mark.skipif(not os.environ.get("DATABASE_URL"), reason="no DATABASE_URL")

TABLES = {
    "roles",
    "interviews",
    "turns",
    "turn_metrics",
    "session_events",
    "eval_jobs",
    "evaluations",
}
NEW_COLUMNS = {
    "turn_metrics": {"eou_ms", "speech_ms", "words", "stt_confidence"},
    "evaluations": {"scale", "weighted_score", "assessed_count", "consistency", "end_reason"},
    "interviews": {"end_reason"},
}
METRIC_COLUMNS = {
    "interview_id", "computed_at", "e2e_p50_ms", "e2e_p95_ms", "over_budget_turns",
    "talk_ratio", "dead_air_count", "dead_air_ms", "interruptions", "reconnects", "strikes",
    "questions_planned", "questions_asked", "probes_total", "criteria_covered",
    "answer_words_avg", "wpm", "time_used_ratio",
}  # fmt: skip
NEW_CHECKS = {"session_events_kind_check"}


def _cfg() -> Config:
    return Config("alembic.ini")


async def _q(sql: str, params: dict | None = None, commit: bool = False):
    from app.db import database_url

    engine = create_async_engine(database_url())
    try:
        async with engine.connect() as conn:
            res = await conn.execute(text(sql), params or {})
            rows = res.fetchall() if res.returns_rows else []
            if commit:
                await conn.commit()
            return rows
    finally:
        await engine.dispose()


def q(sql: str, params: dict | None = None, commit: bool = False):
    return asyncio.run(_q(sql, params, commit))


def _tables() -> set[str]:
    return {r[0] for r in q("select tablename from pg_tables where schemaname = 'public'")}


def _columns(table: str) -> set[str]:
    sql = "select column_name from information_schema.columns where table_name = :t"
    return {r[0] for r in q(sql, {"t": table})}


def _checks() -> dict[str, str]:
    sql = "select conname, pg_get_constraintdef(oid) from pg_constraint where contype = 'c'"
    return {r[0]: r[1] for r in q(sql)}


def _seed() -> uuid.UUID:
    role, iv = uuid.uuid4(), uuid.uuid4()
    q(
        "insert into roles (id, title, jd, criteria, questions, duration_s) "
        "values (:r, 't', 'jd', '[]', '[]', 600)",
        {"r": role},
        commit=True,
    )
    q(
        "insert into interviews (id, role_id, candidate_name, invite_token) "
        "values (:i, :r, 'c', :tok)",
        {"i": iv, "r": role, "tok": str(iv)},
        commit=True,
    )
    return iv


def test_upgrade_then_downgrade() -> None:  # AC-2b.1, AC-2b.2, AC-2b.5
    cfg = _cfg()
    command.upgrade(cfg, "head")
    assert TABLES | {"interview_metrics"} <= _tables()
    for table, cols in NEW_COLUMNS.items():
        assert cols <= _columns(table), table
    assert _columns("interview_metrics") == METRIC_COLUMNS
    checks = _checks()
    assert NEW_CHECKS <= set(checks)
    assert "ended_integrity" in checks["interviews_status_check"]
    command.check(cfg)  # models and migrations agree

    command.downgrade(cfg, "0001")
    assert "interview_metrics" not in _tables()
    for table, cols in NEW_COLUMNS.items():
        assert not cols & _columns(table), table
    checks = _checks()
    assert not NEW_CHECKS & set(checks)
    assert "ended_integrity" not in checks["interviews_status_check"]

    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    assert not (TABLES | {"interview_metrics"}) & _tables()
    command.upgrade(cfg, "head")


def test_bad_kind_and_status_rejected() -> None:  # AC-2b.3
    command.upgrade(_cfg(), "head")
    iv = _seed()
    q(
        "insert into session_events (interview_id, kind) values (:i, 'strike_fixed')",
        {"i": iv},
        commit=True,
    )
    q("update interviews set status = 'ended_integrity' where id = :i", {"i": iv}, commit=True)
    with pytest.raises(IntegrityError):
        q("insert into session_events (interview_id, kind) values (:i, 'dance')", {"i": iv})
    with pytest.raises(IntegrityError):
        q("update interviews set status = 'dancing' where id = :i", {"i": iv})
    q("delete from interviews where id = :i", {"i": iv}, commit=True)


def test_metrics_cascade_on_interview_delete() -> None:  # AC-2b.4
    command.upgrade(_cfg(), "head")
    iv = _seed()
    q(
        "insert into interview_metrics (interview_id, strikes) values (:i, 1)",
        {"i": iv},
        commit=True,
    )
    q("delete from interviews where id = :i", {"i": iv}, commit=True)
    assert q("select 1 from interview_metrics where interview_id = :i", {"i": iv}) == []


def test_upgrade_keeps_0001_rows() -> None:  # AC-2b.6
    cfg = _cfg()
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "0001")
    iv = _seed()
    q(
        "insert into session_events (interview_id, kind) values (:i, 'reconnect')",
        {"i": iv},
        commit=True,
    )
    before = q("select count(*) from roles")[0][0], q("select count(*) from interviews")[0][0]
    command.upgrade(cfg, "head")
    after = q("select count(*) from roles")[0][0], q("select count(*) from interviews")[0][0]
    assert before == after
    assert q("select kind from session_events where interview_id = :i", {"i": iv}) == [
        ("reconnect",)
    ]
    q("delete from interviews where id = :i", {"i": iv}, commit=True)


def test_no_dsn_literal_committed() -> None:  # A-2b.1
    root = pathlib.Path(__file__).resolve().parents[1]
    dsn = re.compile(r"postgres(ql)?(\+\w+)?://[^\s\"']*@")
    for p in [*root.glob("alembic/**/*.py"), *root.glob("app/**/*.py"), root / "alembic.ini"]:
        assert not dsn.search(p.read_text()), p
