"""Fake-candidate harness (iv-5 §8): drives the engine with a fake clock.

MODE "engine" steps the pure engine; MODE "runner" runs the same scenario end to end
through Runner with fake TTS/STT/LLM and no keys (AC-4.4)."""

import asyncio
import json
from dataclasses import dataclass, field

from agent import engine as e
from agent.runner import Runner

MODE = "engine"


@dataclass
class Trace:
    actions: list = field(default_factory=list)
    state: object = None
    turns: list = field(default_factory=list)

    def of(self, cls):
        return [a for a in self.actions if isinstance(a, cls)]

    def says(self, kind=None):
        return [a for a in self.of(e.Say) if kind in (None, a.kind)]

    @property
    def finish(self):
        f = self.of(e.Finish)
        return f[-1].reason if f else None


def run(
    plan, planner=(), events=(), speech_ms=2000, answer_ms=5000, decide_ms=500, until_ms=3_000_000
):
    """events: (at_ms, Event). planner: Decided/DecideFailed list (then 'next').
    The candidate answers answer_ms after each listening starts (None = never)."""
    if MODE == "runner":
        args = (plan, planner, events, speech_ms, answer_ms, decide_ms, until_ms)
        return asyncio.run(_run_runner(*args))
    planner = list(planner)
    st, tr = e.start(plan), Trace()
    queue = sorted(events, key=lambda x: x[0]) + [(0, e.CandidateJoined())]
    speech_at = answer_at = decide_at = None
    seq = 0
    for t in range(0, until_ms + 1, 1000):
        due = sorted((x for x in queue if x[0] <= t), key=lambda x: x[0])
        queue = [x for x in queue if x[0] > t]
        if speech_at is not None and speech_at <= t:
            due.append((t, e.SpeechDone()))
            speech_at = None
        if answer_at is not None and answer_at <= t:
            seq += 1
            due.append((t, e.AnswerEnded(seq, "answer words here", 3)))
            answer_at = None
        if decide_at is not None and decide_at <= t:
            due.append((t, planner.pop(0) if planner else e.Decided("next")))
            decide_at = None
        for _, ev in due + [(t, e.Tick())]:
            before = st.phase
            st, acts = e.step(plan, st, ev, t)
            tr.actions += acts
            for a in acts:
                if isinstance(a, e.Say):
                    speech_at = t + speech_ms
                elif isinstance(a, e.StopSpeech):
                    speech_at = None
                elif isinstance(a, e.CallDecide):
                    decide_at = t + decide_ms
            if st.phase == "listening" and before != "listening" and answer_ms is not None:
                answer_at = t + answer_ms
            if st.phase != "listening":
                answer_at = None
        if st.phase in e.TERMINAL:
            break
    tr.state = st
    return tr


# --- AC-4.4: the same scenarios end to end through Runner, fake STT/TTS/LLM, simulated clock ---


class _TracingRunner(Runner):
    def __init__(self, *a, trace):
        super().__init__(*a)
        self.trace = trace

    async def _do(self, a):
        self.trace.actions.append(a)
        await super()._do(a)


class _FakeFx:
    """Fake TTS (playout ends speech_ms later), fake LLM (scripted, decide_ms later), fake store."""

    def __init__(self, now, speech_ms, decide_ms, trace):
        self.now, self.speech_ms, self.decide_ms, self.trace = now, speech_ms, decide_ms, trace
        self.speech_at = None
        self.pending = None  # (due_ms, future, task)

    async def checkpoint(self, data):
        json.dumps(data)  # must be serialisable, like the real store

    async def say(self, kind, text, q_index):
        self.speech_at = self.now() + self.speech_ms

    async def stop_speech(self):
        self.speech_at = None

    async def set_attrs(self, attrs):
        pass

    async def decide(self, **kw):
        fut = asyncio.get_running_loop().create_future()
        self.pending = (self.now() + self.decide_ms, fut, asyncio.current_task())
        return await fut

    async def append_turn(self, role, q_index, text, interrupted=False):
        self.trace.turns.append((role, q_index, interrupted))

    async def log_event(self, kind, detail):
        pass

    async def finish(self, reason):
        pass


def _wire(r, ev):
    """Route events the way the live session does: browser data topics, else runner.handle."""
    if isinstance(ev, e.Incident | e.IncidentCleared):
        msg = {"kind": ev.kind, "on": isinstance(ev, e.Incident)}
        return r.on_data("incident", json.dumps(msg).encode())
    if isinstance(ev, e.RepeatRequested | e.EndRequested):
        action = "repeat" if isinstance(ev, e.RepeatRequested) else "end"
        return r.on_data("control", json.dumps({"action": action}).encode())
    return r.handle(ev)


async def _run_runner(plan, planner, events, speech_ms, answer_ms, decide_ms, until_ms):
    planner, tr, now = list(planner), Trace(), [0]
    fx = _FakeFx(lambda: now[0], speech_ms, decide_ms, tr)
    r = _TracingRunner(plan, e.start(plan), fx, lambda: now[0], trace=tr)
    queue = sorted(events, key=lambda x: x[0]) + [(0, e.CandidateJoined())]
    answer_at = None

    async def deliver(coro):
        nonlocal answer_at
        before = r.state.phase
        await coro
        await asyncio.sleep(0)  # let a spawned CallDecide reach fx.decide
        if r.state.phase == "listening" and before != "listening" and answer_ms is not None:
            answer_at = now[0] + answer_ms
        if r.state.phase != "listening":
            answer_at = None

    for t in range(0, until_ms + 1, 1000):
        now[0] = t
        due = sorted((x for x in queue if x[0] <= t), key=lambda x: x[0])
        queue = [x for x in queue if x[0] > t]
        # snapshot what is due before handling, exactly like the engine harness
        speech_due = fx.speech_at is not None and fx.speech_at <= t
        answer_due = answer_at is not None and answer_at <= t
        pend = fx.pending if fx.pending and fx.pending[0] <= t else None
        if speech_due:
            fx.speech_at = None
        if answer_due:
            answer_at = None
        if pend:
            fx.pending = None
        for _, ev in due:
            await deliver(_wire(r, ev))
        if speech_due:
            await deliver(r.handle(e.SpeechDone()))
        if answer_due:
            await deliver(r.on_answer("answer words here"))
        if pend:
            pend[1].set_result(planner.pop(0) if planner else e.Decided("next"))
            await deliver(pend[2])
        await deliver(r.handle(e.Tick()))
        if r.state.phase in e.TERMINAL:
            break
    for task in list(r._tasks):
        task.cancel()
    tr.state = r.state
    return tr
