"""SessionFx feeds the TurnMeter: candidate turn ids, planner timing, row writes (AC-4.7)."""

from types import SimpleNamespace as NS

from agent import engine as e
from agent.session_fx import SessionFx


class Store:
    def __init__(self):
        self.rows, self.n = [], 0

    async def append_turn(self, *a):
        self.n += 1
        return self.n

    async def write_metrics(self, row):
        self.rows.append(row)


class Planner:
    async def decide(self, **kw):
        clock.t += 530
        return e.Decided("next")


class Clock:
    t = 0

    def __call__(self):
        return self.t


clock = Clock()


async def test_answer_decide_speak_writes_one_row():
    store = Store()
    fx = SessionFx(None, None, store, Planner(), None, clock=clock)
    clock.t = 4600
    await fx.append_turn("agent", 0, "Q1")  # agent turns are not metered
    await fx.append_turn("candidate", 0, "it was fine", True)  # nor cut-off fragments
    await fx.append_turn("candidate", 0, "I built it")
    assert await fx.decide(question="q") == e.Decided("next")
    fx.meter.on_metric(NS(type="tts_metrics", ttfb=0.8))
    fx.meter.agent_speaking(6000)
    await fx.flush()
    assert store.rows == [
        {
            "turn_id": 3,
            "eou_ms": None,
            "speech_ms": None,
            "words": 3,
            "llm_ttft_ms": 530,
            "tts_ttfb_ms": 800,
            "e2e_ms": 1400,
        }
    ]


def test_default_clock_is_monotonic_ms():
    fx = SessionFx(None, None, Store(), Planner(), None)
    a = fx.clock()
    assert isinstance(a, int) and fx.clock() >= a
