"""LiveKit Agents worker entrypoint. Run: python -m agent.main start

Glue only; the logic is in runner/engine/planner/store/session_fx (unit-tested).
Covered end to end by the live run (iv-4g)."""

import asyncio
import json
import logging
import os
import time

import asyncpg
from livekit import agents
from livekit.agents import Agent, AgentSession, StopResponse
from livekit.plugins import gnani, silero

from agent import engine as e
from agent.config import load
from agent.llm import LLMError, mistral_call
from agent.planner import Planner
from agent.prompts import resume_question_messages
from agent.runner import Runner
from agent.session_fx import SessionFx, plan_from_row
from agent.store import Store, dsn, room_interview_id
from agent.tasks import spawn_task

log = logging.getLogger("intervox.agent")


class InterviewerAgent(Agent):
    def __init__(self, on_answer):
        super().__init__(instructions="Interviewer. Replies come from the engine only.")
        self._on_answer = on_answer

    async def on_user_turn_completed(self, turn_ctx, new_message):
        text = new_message.text_content or ""
        if text.strip():
            spawn_task(self._on_answer(text))
        raise StopResponse


async def entrypoint(ctx: agents.JobContext) -> None:
    cfg = load()
    iid = room_interview_id(ctx.room.name)
    if iid is None:
        log.warning("refusing room: not an interview room")
        return
    pool = await asyncpg.create_pool(dsn(cfg.database_url), min_size=1, max_size=4)
    store = Store(pool, iid)
    row = await store.load()
    if row is None or row["consent_at"] is None:
        log.warning("refusing interview %s: no consent", iid)
        await pool.close()
        return
    resume = (row.get("resume_text") or "").strip()
    st = row.get("state") or {}
    if resume and not st.get("resume_q") and not row["checkpoint"]:
        crit = [c for q in (row["questions"] or []) for c in (q.get("criteria") or [])]
        call = mistral_call(cfg.llm_api_key, cfg.llm_model, cfg.llm_url)
        try:
            raw = await asyncio.wait_for(
                call(resume_question_messages(row.get("title") or "", crit, resume)), 8
            )
            rq = str(json.loads(raw).get("question") or "").strip()
            if 5 <= len(rq.split()) <= 40:
                await store.save_resume_question(rq)
                row["state"] = {**st, "resume_q": rq}
        except (TimeoutError, LLMError, ValueError, AttributeError) as exc:
            log.warning("no resume question for %s: %s", iid, type(exc).__name__)
    try:
        plan = plan_from_row(row)
    except ValueError as exc:  # role has nothing to ask: say so and leave the room
        log.warning("refusing interview %s: %s", iid, exc)
        await pool.close()
        return
    cp = row["checkpoint"]
    state = e.from_checkpoint(cp) if cp else e.start(plan)

    await ctx.connect()
    session = AgentSession(
        stt=gnani.STT(language="en-IN", api_key=cfg.gnani_api_key),
        tts=gnani.TTS(api_key=cfg.gnani_api_key, language="en-IN", synthesize_method="websocket"),
        vad=ctx.proc.userdata["vad"],
        # barge-in (AC-4.2, < 300 ms): VAD-driven, 0.05 s of speech instead of the 0.5 s default;
        # a cough with no words resumes the question (false-interruption guard)
        turn_handling={"interruption": {"mode": "vad", "min_duration": 0.05}},
    )
    stop = asyncio.Event()

    async def on_finish(reason):
        log.info("interview %s finished: %s", iid, reason)
        stop.set()

    planner = Planner(
        mistral_call(cfg.llm_api_key, cfg.llm_model, cfg.llm_url), len(plan.questions)
    )
    planner.resume = resume
    fx = SessionFx(session, ctx.room.local_participant, store, planner, on_finish)
    t0 = time.monotonic()
    runner = Runner(plan, state, fx, lambda: int((time.monotonic() - t0) * 1000))
    fx.runner = runner

    def spawn(coro):
        spawn_task(coro)

    ctx.room.on("data_received", lambda p: spawn(runner.on_data(p.topic or "", p.data)))
    ctx.room.on("participant_disconnected", lambda _p: spawn(runner.handle(e.Disconnected())))
    ctx.room.on("participant_connected", lambda _p: spawn(runner.handle(e.Reconnected())))

    meter = fx.meter

    def on_user_state(ev):
        if ev.new_state == "speaking":
            meter.user_started(fx.clock())
        elif ev.old_state == "speaking":
            meter.user_stopped(fx.clock())
        spawn(fx.flush())

    def on_agent_state(ev):
        if ev.new_state == "speaking":
            meter.agent_speaking(fx.clock())
            spawn(fx.flush())

    def on_metrics(ev):
        meter.on_metric(ev.metrics)
        spawn(fx.flush())

    session.on("user_state_changed", on_user_state)
    session.on("agent_state_changed", on_agent_state)
    session.on("metrics_collected", on_metrics)

    await session.start(InterviewerAgent(runner.on_answer), room=ctx.room)
    await ctx.wait_for_participant()
    await runner.handle(e.Restored() if cp else e.CandidateJoined())
    await runner.tick_loop(stop)
    await asyncio.sleep(2)  # let the goodbye finish playing
    await pool.close()
    ctx.shutdown(reason="interview finished")


def prewarm(proc: agents.JobProcess) -> None:
    proc.userdata["vad"] = silero.VAD.load()  # model loads once per process, not per interview


def main() -> None:
    cfg = load()  # fails fast, names only, before the worker registers
    # :8081 (the SDK default) is taken on the VPS by another service
    port = int(os.environ.get("AGENT_HTTP_PORT", "8091"))
    opts = agents.WorkerOptions(
        entrypoint_fnc=entrypoint, prewarm_fnc=prewarm, agent_name=cfg.agent_name, port=port
    )
    agents.cli.run_app(opts)


if __name__ == "__main__":
    main()
