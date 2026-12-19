"""AC-4.5: runner runs engine actions in order and checkpoints before each Say."""

import asyncio
import json

import pytest

from agent import engine as e
from agent.runner import Runner, is_repeat

PLAN = e.Plan(
    questions=(e.Question("q1", "Tell me about X.", ("depth",)), e.Question("q2", "And Y?"))
)


class FakeFx:
    def __init__(self, decide=None):
        self.log = []
        self.attrs = {}
        self._decide = decide or (lambda **k: e.Decided("next"))

    async def checkpoint(self, data):
        self.log.append(("checkpoint", data["phase"]))

    async def say(self, kind, text, q_index):
        self.log.append(("say", kind, text))

    async def stop_speech(self):
        self.log.append(("stop",))

    async def set_attrs(self, attrs):
        self.attrs.update(attrs)

    async def decide(self, **kw):
        self.log.append(("decide", kw["answers"]))
        return self._decide(**kw)

    async def append_turn(self, role, q_index, text, interrupted=False):
        self.log.append(("turn", role, text, interrupted))

    async def log_event(self, kind, detail):
        self.log.append(("event", kind))

    async def finish(self, reason):
        self.log.append(("finish", reason))


def mk(fx):
    t = [0]

    def clock():
        t[0] += 100
        return t[0]

    return Runner(PLAN, e.start(PLAN), fx, clock)


def kinds(fx):
    return [x[0] for x in fx.log]


async def test_checkpoint_precedes_every_say():
    fx = FakeFx()
    r = mk(fx)
    await r.handle(e.CandidateJoined())
    await r.handle(e.SpeechDone())
    await r.handle(e.SpeechDone())
    await r.on_answer("An answer with some detail.")
    await r.drain()
    ks = [k for k in kinds(fx) if k in ("checkpoint", "say")]
    assert ks.count("say") >= 3
    for i, k in enumerate(ks):
        if k == "say":
            assert ks[i - 1] == "checkpoint" if i else False


async def test_actions_run_in_engine_order_and_attrs_published():
    fx = FakeFx()
    r = mk(fx)
    await r.handle(e.CandidateJoined())
    says = [x for x in fx.log if x[0] == "say"]
    assert says[0][1] == "greeting"
    assert fx.attrs["agent_state"] in ("speaking", "greeting")
    assert fx.attrs["phase"] == r.state.phase and fx.attrs["q_index"] == 0
    assert "q_total" not in fx.attrs  # no question count reaches the browser


async def test_answer_goes_to_decide_and_decision_comes_back():
    fx = FakeFx()
    r = mk(fx)
    await r.handle(e.CandidateJoined())
    await r.handle(e.SpeechDone())  # greeting done -> first question
    await r.handle(e.SpeechDone())  # question done -> listening
    await r.on_answer("I built X with queues.")
    await r.drain()
    assert ("decide", ("I built X with queues.",)) in fx.log
    assert ("turn", "candidate", "I built X with queues.", False) in fx.log
    assert any(x[:2] == ("say", "ack") for x in fx.log)
    assert r.state.q_index == 1


async def test_decide_exception_becomes_decide_failed():
    def boom(**k):
        raise TimeoutError

    fx = FakeFx(decide=boom)
    r = mk(fx)
    for ev in (e.CandidateJoined(), e.SpeechDone(), e.SpeechDone()):
        await r.handle(ev)
    await r.on_answer("answer")
    await r.drain()
    assert r.state.q_index == 1  # DecideFailed -> next question, never blocks


async def test_spoken_repeat_skips_llm():
    fx = FakeFx()
    r = mk(fx)
    for ev in (e.CandidateJoined(), e.SpeechDone(), e.SpeechDone()):
        await r.handle(ev)
    await r.on_answer("Can you repeat the question?")
    await r.drain()
    assert not [x for x in fx.log if x[0] == "decide"]
    assert [x for x in fx.log if x[:2] == ("say", "repeat")]


@pytest.mark.parametrize(
    "text,hit",
    [
        ("repeat", True),
        ("Could you repeat that please?", True),
        ("say that again", True),
        ("Sorry, can you say it again?", True),
        ("I had to repeat the migration twice because the lock timed out", False),
        ("", False),
    ],
)
def test_repeat_regex(text, hit):
    assert is_repeat(text) is hit


async def test_control_and_incident_messages():
    fx = FakeFx()
    r = mk(fx)
    for ev in (e.CandidateJoined(), e.SpeechDone(), e.SpeechDone()):
        await r.handle(ev)
    await r.on_data("incident", json.dumps({"kind": "tab_hidden", "on": True, "t": 1}).encode())
    assert json.loads(fx.attrs["strike"])["kind"] == "tab_hidden"
    await r.on_data("incident", json.dumps({"kind": "tab_hidden", "on": False}).encode())
    assert fx.attrs["strike"] == ""
    await r.on_data("incident", b"{not json")  # ignored
    await r.on_data("incident", json.dumps({"kind": "rm -rf", "on": True}).encode())  # ignored
    await r.on_data("control", json.dumps({"action": "repeat"}).encode())
    await r.on_data("control", json.dumps({"action": "end"}).encode())
    await r.handle(e.SpeechDone())  # goodbye finished playing
    await r.drain()
    assert ("finish", "ended_by_candidate") in fx.log


async def test_barge_in_marks_agent_turn_interrupted():
    fx = FakeFx()
    r = mk(fx)
    await r.handle(e.CandidateJoined())
    await r.handle(e.SpeechDone())  # first question now speaking
    await r.handle(e.BargeIn())
    assert [x for x in fx.log if x[0] == "turn" and x[1] == "agent" and x[3] is True]


async def test_checkpoint_failure_does_not_stop_the_interview():
    fx = FakeFx()

    async def bad(data):
        raise OSError("db down")

    fx.checkpoint = bad
    r = mk(fx)
    await r.handle(e.CandidateJoined())
    assert ("event", "checkpoint_failed") in fx.log
    assert [x for x in fx.log if x[0] == "say"]


async def test_tick_loop_stops():
    fx = FakeFx()
    r = mk(fx)
    stop = asyncio.Event()
    task = asyncio.create_task(r.tick_loop(stop, period_s=0.01))
    await asyncio.sleep(0.03)
    stop.set()
    await task


async def test_prompt_attribute_for_the_live_screen():
    fx = FakeFx()
    r = mk(fx)
    await r.handle(e.CandidateJoined())
    assert "prompt" not in fx.attrs  # the greeting is not a question
    await r.handle(e.SpeechDone())
    assert json.loads(fx.attrs["prompt"]) == {"kind": "question", "text": "Tell me about X."}
