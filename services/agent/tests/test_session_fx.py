"""SessionFx maps runner effects onto the live session (AGENT.md §3), with fakes."""

import asyncio

from agent import engine as e
from agent.session_fx import SessionFx, plan_from_row


class Handle:
    def __init__(self):
        self.cbs, self.interrupted, self._done, self.forced = [], False, False, None

    def add_done_callback(self, cb):
        self.cbs.append(cb)

    def done(self):
        return self._done

    def interrupt(self, force=False):
        self.forced = force

    def finish(self, interrupted=False):
        self.interrupted, self._done = interrupted, True
        for cb in self.cbs:
            cb(self)


class Session:
    def __init__(self):
        self.said = []

    def say(self, text, allow_interruptions=True):
        h = Handle()
        self.said.append((text, allow_interruptions, h))
        return h


class Part:
    def __init__(self):
        self.attrs = {}

    async def set_attributes(self, a):
        self.attrs.update(a)


class Rec:
    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        async def f(*a, **k):
            self.calls.append((name, a))
            return e.Decided("next") if name == "decide" else None

        return f


def mk():
    store, planner, runner, finished = Rec(), Rec(), Rec(), []

    async def on_finish(r):
        finished.append(r)

    fx = SessionFx(Session(), Part(), store, planner, on_finish)
    fx.runner = runner
    return fx, store, runner, finished


async def settle():
    for _ in range(3):
        await asyncio.sleep(0)


async def test_say_then_playout_saves_turn_and_sends_speech_done():
    fx, store, runner, _ = mk()
    await fx.say("question", "Tell me about X.", 0)
    text, allow, h = fx.session.said[0]
    assert (text, allow) == ("Tell me about X.", True)
    h.finish()
    await settle()
    assert ("append_turn", ("agent", 0, "Tell me about X.")) in store.calls
    assert runner.calls[-1][0] == "handle" and isinstance(runner.calls[-1][1][0], e.SpeechDone)


async def test_interrupted_playout_is_barge_in():
    fx, store, runner, _ = mk()
    await fx.say("question", "Tell me", 0)
    fx.session.said[0][2].finish(interrupted=True)
    await settle()
    assert isinstance(runner.calls[-1][1][0], e.BargeIn)
    assert not [c for c in store.calls if c[0] == "append_turn"]


async def test_goodbye_cannot_be_interrupted_and_stop_forces():
    fx, *_ = mk()
    await fx.say("goodbye", "Bye", 3)
    assert fx.session.said[0][1] is False
    await fx.stop_speech()
    assert fx.session.said[0][2].forced is True
    fx.session.said[0][2]._done = True
    fx.session.said[0][2].forced = None
    await fx.stop_speech()
    assert fx.session.said[0][2].forced is None


async def test_attrs_stringified_and_ports_forward():
    fx, store, _, finished = mk()
    await fx.stop_speech()  # nothing playing: no error
    await fx.set_attrs({"q_index": 2, "phase": "asking"})
    assert fx.participant.attrs == {"q_index": "2", "phase": "asking"}
    assert (await fx.decide(question="Q")) == e.Decided("next")
    await fx.checkpoint({"v": 1})
    await fx.append_turn("candidate", 1, "hi")
    await fx.log_event("interrupt")
    await fx.finish("completed")
    names = [c[0] for c in store.calls]
    assert names == ["checkpoint", "append_turn", "log_event", "finish"]
    assert finished == ["completed"]


def test_plan_from_row():
    p = plan_from_row(
        {
            "duration_s": 600,
            "questions": [
                {"id": "q1", "text": "A?", "criteria": ["depth"], "weight": 2},
                {"text": "B?"},
            ],
        }
    )
    assert p.duration_s == 600
    assert p.questions[0] == e.Question("q1", "A?", ("depth",), 2.0)
    assert p.questions[1] == e.Question("1", "B?", (), 1.0)


def test_plan_from_row_refuses_a_role_with_no_questions():
    """A role with no questions must fail loudly here, not IndexError mid-interview."""
    import pytest

    with pytest.raises(ValueError, match="no questions"):
        plan_from_row({"duration_s": 600, "questions": []})


def test_plan_from_row_skips_blank_questions():
    p = plan_from_row({"duration_s": 600, "questions": [{"text": "  "}, {"text": "Real?"}]})
    assert [q.text for q in p.questions] == ["Real?"]


def test_plan_from_row_refuses_when_every_question_is_blank():
    import pytest

    with pytest.raises(ValueError, match="no questions"):
        plan_from_row({"duration_s": 600, "questions": [{"text": ""}]})


async def test_self_stopped_playout_is_not_a_barge_in():
    """When we stop speech ourselves (repeat, end, strike), the interrupted handle's
    done callback must not spawn a BargeIn - it would cut the next thing said."""
    fx, store, runner, _ = mk()
    await fx.say("question", "Tell me", 0)
    await fx.stop_speech()
    fx.session.said[0][2].finish(interrupted=True)
    await settle()
    assert not [c for c in runner.calls if c[0] == "handle"]
    assert not [c for c in store.calls if c[0] == "append_turn"]
