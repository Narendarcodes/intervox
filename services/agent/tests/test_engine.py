"""iv-5b: flow, decide, time, barge-in, repeat, end, totality (AC-5.1..5.5, 5.8)."""

import ast
import pathlib

import harness
import pytest
from harness import run

from agent import engine as e

Q = tuple(e.Question(f"q{i}", f"Question {i}?", (f"c{i}",)) for i in range(5))
PLAN = e.Plan(questions=Q, duration_s=900)
pytestmark = pytest.mark.usefixtures("harness_mode")


def test_1_happy_path():
    tr = run(PLAN)
    assert [s.q_index for s in tr.says("question")] == [0, 1, 2, 3, 4]
    assert tr.says("greeting") and tr.says("goodbye")
    assert tr.finish == "completed" and tr.state.phase == "completed"
    if harness.MODE == "runner":  # candidate turns reached the store port
        assert [q for r, q, _ in tr.turns if r == "candidate"] == [0, 1, 2, 3, 4]


def test_2_probe_cap():
    tr = run(PLAN, planner=[e.Decided("probe", "Why?")] * 100)
    assert [p.q_index for p in tr.says("probe")] == [i for i in range(5) for _ in range(2)]
    assert tr.finish == "completed"


def test_3_solid_answer_with_criteria_covered_never_probes():
    d = e.Decided("probe", "More?", covered_criteria=("c0",), answer_quality="solid")
    tr = run(PLAN, planner=[d])
    assert not tr.says("probe")


def test_4_no_probe_past_question_budget():
    # budget per question = 900/5 = 180 s; a 200 s answer exhausts it
    tr = run(PLAN, planner=[e.Decided("probe", "Why?")], answer_ms=200_000)
    assert not tr.says("probe")
    assert tr.of(e.CallDecide)[0].over_budget


def test_5_time_bounds():
    # 100%: the answer in progress finishes, then it closes (no new question).
    tr = run(e.Plan(Q, duration_s=60), answer_ms=50_000)
    asked = tr.says("question")
    assert len(asked) == 2 and tr.finish == "completed"
    assert tr.state.active_ms <= 66_000
    # 110%: an answer that never ends is cut at 110% exactly.
    tr = run(e.Plan(Q, duration_s=60), answer_ms=None)
    assert tr.of(e.StopSpeech) and tr.finish == "completed"
    assert tr.state.active_ms == 66_000


def test_6_decide_failed_moves_on():
    tr = run(PLAN, planner=[e.DecideFailed("timeout")] * 5)
    assert len(tr.says("question")) == 5 and not tr.says("probe")


def test_7_barge_in_during_question():
    tr = run(PLAN, events=[(3000, e.BargeIn())], speech_ms=3000)
    assert tr.of(e.MarkInterrupted) and tr.of(e.StopSpeech)
    assert e.SetAgentState("interrupted") in tr.actions
    assert any(a.kind == "interrupt" for a in tr.of(e.LogEvent))
    assert tr.finish == "completed"


def test_8_repeat_keeps_probe_count():
    tr = run(PLAN, planner=[e.Decided("probe", "Why?")] * 100, events=[(5000, e.RepeatRequested())])
    rep = tr.says("repeat")
    assert len(rep) == 1 and rep[0].text == "Question 0?"
    assert len(tr.says("probe")) == 10


def test_17_step_is_total_and_terminal_is_silent():
    events = [
        e.CandidateJoined(),
        e.SpeechDone(),
        e.BargeIn(),
        e.AnswerEnded(1, "x", 1),
        e.Decided("probe", "f"),
        e.Decided("next"),
        e.Decided("close"),
        e.DecideFailed("x"),
        e.RepeatRequested(),
        e.EndRequested(),
        e.Tick(),
    ]
    for phase in e.ACTIVE | e.TERMINAL:
        for ev in events:
            st = e.start(PLAN)
            st.phase = phase
            st2, acts = e.step(PLAN, st, ev, 1000)
            if phase in e.TERMINAL:
                assert acts == [] and st2.phase == phase


def test_18_candidate_end():
    tr = run(PLAN, events=[(20_000, e.EndRequested())])
    assert tr.finish == "ended_by_candidate" and tr.says("goodbye")
    assert tr.state.phase == "completed"


def test_engine_imports_stdlib_only():
    src = pathlib.Path(e.__file__).read_text()
    names = {
        n.names[0].name if isinstance(n, ast.Import) else n.module
        for n in ast.walk(ast.parse(src))
        if isinstance(n, ast.Import | ast.ImportFrom)
    }
    assert names <= {"copy", "dataclasses", "itertools"}
