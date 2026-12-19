"""Live effects port for the runner (AGENT.md §3): AgentSession speech, room attributes,
planner and store. Kept free of LiveKit imports so it is unit-tested with fakes."""

import asyncio

from agent import engine as e


def plan_from_row(row: dict) -> e.Plan:
    qs = tuple(
        e.Question(
            str(q.get("id", i)),
            q["text"],
            tuple(q.get("criteria") or ()),
            float(q.get("weight") or 1.0),
        )
        for i, q in enumerate(row["questions"])
    )
    return e.Plan(questions=qs, duration_s=int(row["duration_s"]))


class SessionFx:
    def __init__(self, session, participant, store, planner, on_finish):
        self.session, self.participant = session, participant
        self.store, self.planner, self.on_finish = store, planner, on_finish
        self.runner = None  # set after the Runner is built
        self._handle = None
        self._tasks: set[asyncio.Task] = set()

    def _spawn(self, coro) -> None:
        t = asyncio.get_running_loop().create_task(coro)
        self._tasks.add(t)
        t.add_done_callback(self._tasks.discard)

    async def say(self, kind, text, q_index):
        h = self.session.say(text, allow_interruptions=kind != "goodbye")
        self._handle = h

        def done(_h):
            if _h.interrupted:
                self._spawn(self.runner.handle(e.BargeIn()))
            else:
                self._spawn(self._spoken(text, q_index))

        h.add_done_callback(done)

    async def _spoken(self, text, q_index):
        await self.store.append_turn("agent", q_index, text)
        await self.runner.handle(e.SpeechDone())

    async def stop_speech(self):
        if self._handle is not None and not self._handle.done():
            self._handle.interrupt(force=True)

    async def set_attrs(self, attrs):
        await self.participant.set_attributes({k: str(v) for k, v in attrs.items()})

    async def decide(self, **kw):
        return await self.planner.decide(**kw)

    async def checkpoint(self, data):
        await self.store.checkpoint(data)

    async def append_turn(self, role, q_index, text, interrupted=False):
        await self.store.append_turn(role, q_index, text, interrupted)

    async def log_event(self, kind, detail=""):
        await self.store.log_event(kind, detail)

    async def finish(self, reason):
        await self.store.finish(reason)
        await self.on_finish(reason)
