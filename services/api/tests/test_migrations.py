"""Runs the Alembic migrations against a real Postgres (DATABASE_URL); skipped without one."""

import asyncio
import os

import pytest
from alembic.config import Config
from sqlalchemy import text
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


async def _tables() -> set[str]:
    from app.db import database_url

    engine = create_async_engine(database_url())
    async with engine.connect() as conn:
        rows = await conn.execute(
            text("select tablename from pg_tables where schemaname = 'public'")
        )
        names = {r[0] for r in rows}
    await engine.dispose()
    return names


def test_upgrade_then_downgrade() -> None:
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "head")
    assert TABLES <= asyncio.run(_tables())
    command.check(cfg)  # models and migrations agree
    command.downgrade(cfg, "base")
    assert not TABLES & asyncio.run(_tables())
    command.upgrade(cfg, "head")
