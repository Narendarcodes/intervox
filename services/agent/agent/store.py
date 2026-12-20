"""Postgres side of the runner (AGENT.md §2): turns, events, checkpoint, finish.

The checkpoint is merged into interviews.state under "checkpoint", so the API's keys there
(invite_expires_at) survive. Write errors propagate; the runner logs them and keeps going.
"""

import json
import uuid

import asyncpg

STATUS = {
    "completed": "completed",
    "ended_by_candidate": "completed",
    "ended_integrity": "completed",
    "abandoned": "abandoned",
}

# session_events_kind_check; anything else (checkpoint_failed, decide errors) is stored as error
EVENT_KINDS = {
    "reconnect",
    "disconnect",
    "interrupt",
    "error",
    "strike_tab_hidden",
    "strike_mic_lost",
    "strike_camera_lost",
    "strike_fixed",
    "strike_timeout",
}


def dsn(database_url: str) -> str:
    return database_url.replace("postgresql+asyncpg://", "postgresql://", 1)


def room_interview_id(room_name: str) -> uuid.UUID | None:
    """The API names rooms iv-<interview id> (routes/invites.py join)."""
    if not room_name.startswith("iv-"):
        return None
    try:
        return uuid.UUID(room_name[3:])
    except ValueError:
        return None


class Store:
    def __init__(self, pool: asyncpg.Pool, interview_id: uuid.UUID):
        self.pool, self.id = pool, interview_id

    async def load(self) -> dict | None:
        """The interview with its role, or None. Callers refuse when consent_at is null."""
        row = await self.pool.fetchrow(
            "SELECT i.candidate_name, i.consent_at, i.status, i.state, i.resume_text, r.title, r.questions,"
            " r.duration_s FROM interviews i JOIN roles r ON r.id = i.role_id WHERE i.id = $1",
            self.id,
        )
        if row is None:
            return None
        d = dict(row)
        for k in ("state", "questions"):
            if isinstance(d[k], str):
                d[k] = json.loads(d[k])
        d["checkpoint"] = (d["state"] or {}).get("checkpoint")
        return d

    async def save_resume_question(self, text: str) -> None:
        await self.pool.execute(
            "UPDATE interviews SET state = coalesce(state, '{}'::jsonb)"
            " || jsonb_build_object('resume_q', $2::text) WHERE id = $1",
            self.id,
            text,
        )

    async def checkpoint(self, data: dict) -> None:
        await self.pool.execute(
            "UPDATE interviews SET state = coalesce(state, '{}'::jsonb)"
            " || jsonb_build_object('checkpoint', $2::jsonb),"
            " status = CASE WHEN status IN ('consented', 'paused') THEN 'live' ELSE status END,"
            " started_at = coalesce(started_at, now()) WHERE id = $1",
            self.id,
            json.dumps(data),
        )

    async def append_turn(self, role, q_index, text, interrupted=False) -> int:
        # seq is max+1, so concurrent appends (an STT turn racing the playout
        # callback, or two workers after a resume) must serialize per interview.
        # Locking the interview row makes the read-modify-write atomic; without it
        # two appends read the same max and the second violates turns_interview_seq_key.
        async with self.pool.acquire() as conn, conn.transaction():
            await conn.execute("SELECT id FROM interviews WHERE id = $1 FOR UPDATE", self.id)
            return await conn.fetchval(
                "INSERT INTO turns (interview_id, seq, speaker, text, q_index, interrupted, ended_at)"
                " SELECT $1, coalesce(max(seq), 0) + 1, $2, $3, $4, $5, now()"
                " FROM turns WHERE interview_id = $1 RETURNING id",
                self.id,
                role,
                text,
                q_index,
                interrupted,
            )

    async def write_metrics(self, row: dict) -> None:
        cols = (
            "turn_id",
            "stt_ms",
            "llm_ttft_ms",
            "tts_ttfb_ms",
            "e2e_ms",
            "eou_ms",
            "speech_ms",
            "words",
        )
        await self.pool.execute(
            f"INSERT INTO turn_metrics ({', '.join(cols)}) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)"
            " ON CONFLICT (turn_id) DO NOTHING",
            *(row.get(c) for c in cols),
        )

    async def log_event(self, kind: str, detail: str = "") -> None:
        if kind not in EVENT_KINDS:
            kind, detail = "error", f"{kind}:{detail}" if detail else kind
        await self.pool.execute(
            "INSERT INTO session_events (interview_id, kind, detail) VALUES ($1, $2, $3::jsonb)",
            self.id,
            kind,
            json.dumps({"detail": detail} if detail else {}),
        )

    async def finish(self, reason: str) -> None:
        async with self.pool.acquire() as c, c.transaction():
            await c.execute(
                "UPDATE interviews SET status = $2, end_reason = $3, ended_at = now()"
                " WHERE id = $1",
                self.id,
                STATUS[reason],
                reason,
            )
            if reason != "abandoned":
                await c.execute("INSERT INTO eval_jobs (interview_id) VALUES ($1)", self.id)
