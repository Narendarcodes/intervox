"""Runner (AGENT.md §2-3): owns State, turns inputs into engine events, runs actions in order.

Effects (`fx`) is the side-effect port: the live session in main.py, fakes in tests.
Every action batch persists its Checkpoint first, so a Say is never heard before its state is
saved (AC-4.5). A failed checkpoint is logged and the interview keeps going (AGENT.md §8).
"""

import asyncio
import copy
import json
import re

from agent import engine as e
from agent.tasks import log_task_exception

_REPEAT = re.compile(
    r"^\W*(sorry\W*)?((can|could) you |please )?(repeat|say (that|it) again)"
    r"( (that|it|the question))?( please)?\W*$",
    re.IGNORECASE,
)
INCIDENT_KINDS = {"tab_hidden", "mic_lost", "camera_lost"}
# Gnani can split one answer into two finals ~1 s apart; a final this soon after the last one
# continues that answer: state rolls back to before it and the merged text is judged once.
MERGE_MS = 1500


def is_repeat(text: str) -> bool:
    return bool(_REPEAT.match(text.strip()))


class Runner:
    def __init__(self, plan: e.Plan, state: e.State, fx, clock):
        self.plan, self.state, self.fx, self.clock = plan, state, fx, clock
        self._lock = asyncio.Lock()
        self._tasks: set[asyncio.Task] = set()
        self._answers: dict[int, str] = {}
        self._seq = 0
        self._speaking: str | None = None
        self._gen = 0  # bumps on a merge; decisions from an older generation are dropped
        self._pre: e.State | None = None  # state before the last answer
        self._last_ms: int | None = None

    async def handle(self, event) -> None:
        async with self._lock:
            self.state, actions = e.step(self.plan, self.state, event, self.clock())
            cps = [a for a in actions if isinstance(a, e.Checkpoint)]
            for cp in cps[-1:]:
                await self._checkpoint(cp.data)
            for a in actions:
                if not isinstance(a, e.Checkpoint):
                    await self._do(a)
            await self.fx.set_attrs({"phase": self.state.phase, "q_index": self.state.q_index})

    async def on_answer(self, text: str) -> None:
        if is_repeat(text):
            await self.handle(e.RepeatRequested())
            return
        if self.state.phase in ("greeting", "asking"):
            # The candidate spoke over the agent. The VAD barge-in and the STT turn
            # race each other; if the answer is handled first the engine is still in
            # greeting/asking, has no branch for AnswerEnded there, and the answer is
            # silently dropped (the interview then never asks its first question).
            await self.handle(e.BargeIn())
        now = self.clock()
        async with self._lock:
            merge = self._pre is not None and now - (self._last_ms or 0) <= MERGE_MS
            if merge:
                full = f"{self._answers[self._seq]} {text}"
                self.state, self._gen = copy.deepcopy(self._pre), self._gen + 1
            else:
                self._seq, full = self._seq + 1, text
                self._pre = copy.deepcopy(self.state) if self.state.phase == "listening" else None
            self._answers[self._seq], self._last_ms = full, now
        if merge:
            await self.fx.stop_speech()
        await self.fx.append_turn("candidate", self.state.q_index, text)
        await self.handle(e.AnswerEnded(self._seq, full, len(full.split())))

    async def on_data(self, topic: str, payload: bytes) -> None:
        try:
            msg = json.loads(payload)
        except ValueError:
            return
        if topic == "incident" and msg.get("kind") in INCIDENT_KINDS:
            ev = e.Incident if msg.get("on") else e.IncidentCleared
            await self.handle(ev(msg["kind"]))
        elif topic == "control" and msg.get("action") == "repeat":
            await self.handle(e.RepeatRequested())
        elif topic == "control" and msg.get("action") == "end":
            await self.handle(e.EndRequested())

    async def tick_loop(self, stop: asyncio.Event, period_s: float = 1.0) -> None:
        while not stop.is_set():
            try:
                await asyncio.wait_for(stop.wait(), period_s)
            except TimeoutError:
                await self.handle(e.Tick())

    async def drain(self) -> None:
        while self._tasks:
            await asyncio.gather(*list(self._tasks))

    async def _checkpoint(self, data: dict) -> None:
        try:
            await self.fx.checkpoint(data)
        except Exception as exc:  # noqa: BLE001 - any DB error: keep going, state stays in memory
            await self.fx.log_event("checkpoint_failed", type(exc).__name__)

    async def _do(self, a) -> None:
        fx = self.fx
        if isinstance(a, e.Say):
            self._speaking = a.text
            await fx.say(a.kind, a.text, a.q_index)
            if a.kind in ("question", "probe", "repeat"):  # c3 Live question card
                await fx.set_attrs({"prompt": json.dumps({"kind": a.kind, "text": a.text})})
        elif isinstance(a, e.StopSpeech):
            await fx.stop_speech()
        elif isinstance(a, e.SetAgentState):
            await fx.set_attrs({"agent_state": a.state})
        elif isinstance(a, e.MarkInterrupted):
            await fx.append_turn("agent", self.state.q_index, self._speaking or "", True)
        elif isinstance(a, e.ShowStrike):
            strike = {"kind": a.kind, "chance": a.chance, "seconds_left": a.seconds_left}
            await fx.set_attrs({"strike": json.dumps(strike)})
        elif isinstance(a, e.HideOverlay):
            await fx.set_attrs({"strike": ""})
        elif isinstance(a, e.LogEvent):
            await fx.log_event(a.kind, a.detail)
        elif isinstance(a, e.CallDecide):
            self._spawn(self._decide(a, self._gen))
        elif isinstance(a, e.Finish):
            await fx.finish(a.reason)

    def _spawn(self, coro) -> None:
        t = asyncio.create_task(coro)
        t.add_done_callback(log_task_exception)
        self._tasks.add(t)
        t.add_done_callback(self._tasks.discard)

    async def _decide(self, a: e.CallDecide, gen: int = 0) -> None:
        q = self.plan.questions[a.q_index]
        answers = tuple(self._answers.get(s, "") for s in a.answer_turn_seqs)
        try:
            result = await self.fx.decide(
                question=q.text,
                criteria=q.criteria,
                answers=answers,
                probes_left=a.probes_left,
                over_budget=a.over_budget,
                q_index=a.q_index,
            )
        except Exception as exc:  # noqa: BLE001 - any planner error must become DecideFailed
            result = e.DecideFailed(type(exc).__name__)
        if gen == self._gen:
            await self.handle(result)
