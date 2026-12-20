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


# iv-4h.3: Gnani sometimes sends one answer as two finals ~1 s apart (live runs 19 Dec).
def at(fx, times):
    t = iter(times)
    return Runner(PLAN, e.start(PLAN), fx, lambda: next(t, 99_999))


async def _to_listening(r):
    await r.handle(e.CandidateJoined())
    await r.handle(e.SpeechDone())
    await r.handle(e.SpeechDone())


def decides(fx):
    return [x[1] for x in fx.log if x[0] == "decide"]


async def test_late_second_final_merges_into_the_same_answer():
    fx = FakeFx()
    r = at(fx, [0, 1, 2, 1000, 1001, 1002, 1003, 1900, 1901, 1902, 1903])
    await _to_listening(r)
    await r.on_answer("I built a loan app")
    await r.drain()
    assert r.state.q_index == 1  # fake planner moved on to Q2
    await r.on_answer("and scaled it on Azure")
    await r.drain()
    assert decides(fx)[-1] == ("I built a loan app and scaled it on Azure",)
    assert ("stop",) in fx.log
    assert r.state.q_index == 1 and r.state.phase == "asking"
    assert [x for x in fx.log if x[:2] == ("say", "question")][-1][2] == "And Y?"


async def test_stale_decision_is_dropped_after_a_merge():
    gate = asyncio.Event()
    calls = []

    async def slow(**kw):
        calls.append(kw["answers"])
        if len(calls) == 1:
            await gate.wait()
        return e.Decided("next")

    fx = FakeFx()
    fx.decide = slow
    r = at(fx, [0, 1, 2, 1000, 1001, 1500, 1501, 1502, 1503, 1504])
    await _to_listening(r)
    await r.on_answer("part one")
    await asyncio.sleep(0)
    await r.on_answer("part two")
    gate.set()
    await r.drain()
    assert calls[-1] == ("part one part two",)
    assert [x[2] for x in fx.log if x[:2] == ("say", "question")].count("And Y?") == 1


async def test_a_final_after_the_window_is_a_new_answer():
    fx = FakeFx()
    r = at(fx, [0, 1, 2, 1000, 1001, 1002, 1003, 9000, 9001, 9002, 9003, 9004, 9005])
    await _to_listening(r)
    await r.on_answer("answer to q1")
    await r.drain()
    await r.handle(e.SpeechDone())  # Q2 finished playing
    await r.on_answer("answer to q2")
    await r.drain()
    assert decides(fx)[-1] == ("answer to q2",)
    assert ("stop",) not in fx.log


async def test_answer_during_greeting_is_not_dropped():
    """The candidate speaks while the greeting still plays. The STT turn and the VAD
    barge-in race; if the answer is handled first the engine is still in greeting, has
    no AnswerEnded branch there, and the answer is silently dropped - the interview
    then never asks its first question. The runner must barge in first."""
    fx = FakeFx()
    r = mk(fx)
    await r.handle(e.CandidateJoined())
    assert r.state.phase == "greeting"
    await r.on_answer("hi")
    await r.drain()
    assert ("turn", "candidate", "hi", False) in fx.log
    assert ("say", "ack", "Got it.") in fx.log  # the answer reached the deciding branch
    assert decides(fx) == [("hi",)]
