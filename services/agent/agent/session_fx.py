"""Live effects port for the runner (AGENT.md §3): AgentSession speech, room attributes,
planner and store. Kept free of LiveKit imports so it is unit-tested with fakes."""

import asyncio
import time

from agent import engine as e
from agent.metrics import TurnMeter
from agent.tasks import log_task_exception


def plan_from_row(row: dict) -> e.Plan:
    """Build the plan, or raise ValueError when the role has nothing to ask.

    A role with no questions used to reach the engine and crash at the first ask
    (`plan.questions[0]`), killing the session silently. Refusing here means the
    worker logs why and leaves the room instead.
    """
    qs = tuple(
        e.Question(
            str(q.get("id", i)),
            (q.get("text") or "").strip(),
            tuple(q.get("criteria") or ()),
            float(q.get("weight") or 1.0),
        )
        for i, q in enumerate(row["questions"] or [])
    )
    qs = tuple(q for q in qs if q.text)
    if not qs:
        raise ValueError("role has no questions")
    rq = ((row.get("state") or {}).get("resume_q") or "").strip()
    if rq:
        crit = tuple(dict.fromkeys(c for q in qs for c in q.criteria))[:4]
        qs = (e.Question("resume", rq, crit, 1.0),) + qs
    return e.Plan(questions=qs, duration_s=int(row["duration_s"]))


class SessionFx:
    def __init__(self, session, participant, store, planner, on_finish, clock=None):
        self.session, self.participant = session, participant
        self.clock = clock or (lambda: int(time.monotonic() * 1000))
        self.meter = TurnMeter()
        self.store, self.planner, self.on_finish = store, planner, on_finish
        self.runner = None  # set after the Runner is built
        self._handle = None
        self._stopping = False  # set when WE stop speech; the done callback must not barge in
        self._tasks: set[asyncio.Task] = set()

    def _spawn(self, coro) -> None:
        t = asyncio.get_running_loop().create_task(coro)
        t.add_done_callback(log_task_exception)
        self._tasks.add(t)
        t.add_done_callback(self._tasks.discard)

    async def say(self, kind, text, q_index):
        h = self.session.say(text, allow_interruptions=kind != "goodbye")
        self._handle = h

        def done(_h):
            if _h.interrupted:
                if self._stopping:
                    # We interrupted this speech ourselves (repeat, end, strike...):
                    # a barge-in here would cut the next thing the engine says.
                    self._stopping = False
                else:
                    self._spawn(self.runner.handle(e.BargeIn()))
            else:
                self._spawn(self._spoken(text, q_index))

        h.add_done_callback(done)

    async def _spoken(self, text, q_index):
        await self.store.append_turn("agent", q_index, text)
        await self.runner.handle(e.SpeechDone())

    async def stop_speech(self):
        if self._handle is not None and not self._handle.done():
            self._stopping = True
            self._handle.interrupt(force=True)

    async def set_attrs(self, attrs):
        await self.participant.set_attributes({k: str(v) for k, v in attrs.items()})

    async def decide(self, **kw):
        t0 = self.clock()
        result = await self.planner.decide(**kw)
        self.meter.decided(self.clock() - t0)
        return result

    async def checkpoint(self, data):
        await self.store.checkpoint(data)

    async def append_turn(self, role, q_index, text, interrupted=False):
        tid = await self.store.append_turn(role, q_index, text, interrupted)
        if role == "candidate" and not interrupted:
            self.meter.answer(tid, text, self.clock())
            await self.flush()

    async def flush(self):
        for row in self.meter.drain():
            await self.store.write_metrics(row)

    async def log_event(self, kind, detail=""):
        await self.store.log_event(kind, detail)

    async def finish(self, reason):
        await self.store.finish(reason)
        await self.on_finish(reason)
