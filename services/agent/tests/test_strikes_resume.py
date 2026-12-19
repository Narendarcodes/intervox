"""iv-5c: strikes, network drop/rejoin, restore, checkpoint (AC-5.6, AC-5.7; A-5.3, A-5.4)."""

import json

import pytest
from harness import run

from agent import engine as e

Q = tuple(e.Question(f"q{i}", f"Question {i}?", (f"c{i}",)) for i in range(5))
PLAN = e.Plan(questions=Q, duration_s=900)
pytestmark = pytest.mark.usefixtures("harness_mode")
# Harness timeline: greeting 0-2 s, q0 spoken 2-4 s, listening from 4 s, answer at 9 s.


def _listening():
    st = e.start(PLAN)
    for ev, t in [(e.CandidateJoined(), 0), (e.SpeechDone(), 2000), (e.SpeechDone(), 4000)]:
        st, _ = e.step(PLAN, st, ev, t)
    assert st.phase == "listening"
    return st


def test_9_strike_fixed_resumes_same_question_and_clock_excludes_hold():
    st = _listening()
    st, acts = e.step(PLAN, st, e.Incident("tab_hidden"), 6000)
    assert st.phase == "strike_hold" and e.ShowStrike("tab_hidden", 1, 3, 10) in acts
    held = st.active_ms
    for t in range(7000, 15001, 1000):
        st, _ = e.step(PLAN, st, e.Tick(), t)
    st, acts = e.step(PLAN, st, e.IncidentCleared("tab_hidden"), 15000)
    assert st.active_ms == held and st.phase == "asking"
    assert e.HideOverlay() in acts and e.Say("repeat", "Question 0?", 0) in acts
    tr = run(
        PLAN, events=[(6000, e.Incident("tab_hidden")), (15000, e.IncidentCleared("tab_hidden"))]
    )
    assert tr.finish == "completed" and tr.state.strikes == 1


def test_10_strike_not_fixed_ends_integrity():
    tr = run(PLAN, events=[(6000, e.Incident("mic_lost"))])
    assert tr.finish == "ended_integrity" and tr.state.phase == "ended_integrity"
    assert any(a.kind == "strike_timeout" for a in tr.of(e.LogEvent))


def test_11_third_strike_ends_integrity():
    evs = []
    for t in (6000, 20000, 34000):  # all three land before the run ends (~58 s)
        evs += [(t, e.Incident("tab_hidden")), (t + 2000, e.IncidentCleared("tab_hidden"))]
    tr = run(PLAN, events=evs)
    assert [s.chance for s in tr.of(e.ShowStrike)] == [1, 2]
    assert tr.finish == "ended_integrity" and tr.state.strikes == 3


def test_12_different_kind_in_hold_counts_same_kind_ignored():
    st = _listening()
    st, _ = e.step(PLAN, st, e.Incident("tab_hidden"), 6000)
    st, acts = e.step(PLAN, st, e.Incident("tab_hidden"), 7000)
    assert st.strikes == 1 and acts == []
    st, _ = e.step(PLAN, st, e.Incident("camera_lost"), 8000)
    assert st.strikes == 2 and st.hold_left_ms == 8000  # deadline not extended
    st, _ = e.step(PLAN, st, e.IncidentCleared("tab_hidden"), 9000)
    assert st.phase == "strike_hold"
    st, _ = e.step(PLAN, st, e.IncidentCleared("camera_lost"), 9000)
    assert st.phase == "asking"


def test_13_drop_and_rejoin_keeps_question_without_strike():
    tr = run(
        PLAN,
        events=[
            (6000, e.Disconnected()),
            (546_000, e.Incident("tab_hidden")),
            (546_000, e.Reconnected()),
        ],
    )
    assert tr.state.strikes == 0 and tr.finish == "completed"
    wb = tr.says("welcome_back")
    assert len(wb) == 1 and tr.says("repeat")[0].q_index == 0
    assert any(a.kind == "reconnect" for a in tr.of(e.LogEvent))


def test_14_no_rejoin_is_abandoned():
    tr = run(PLAN, events=[(6000, e.Disconnected())])
    assert tr.finish == "abandoned" and tr.state.phase == "abandoned"


def test_15_restore_on_new_worker_keeps_question():
    tr = run(PLAN, until_ms=31_000)
    cp = json.loads(json.dumps(e.to_checkpoint(tr.state)))
    st = e.from_checkpoint(cp)
    st, acts = e.step(PLAN, st, e.Restored(), 0)
    assert acts[0] == e.Say("welcome_back", e.WELCOME_BACK, tr.state.q_index)
    assert e.Say("repeat", tr.state.last_prompt, tr.state.q_index) in acts
    done, _ = e.step(PLAN, e.from_checkpoint({**cp, "phase": "completed"}), e.Restored(), 0)
    assert done.phase == "completed"


def test_16_checkpoint_round_trip_and_rejects_malformed():
    st = _listening()
    st, _ = e.step(PLAN, st, e.Incident("tab_hidden"), 6000)
    cp = e.to_checkpoint(st)
    assert e.to_checkpoint(e.from_checkpoint(cp)) == cp
    for bad in (
        {**cp, "v": 2},
        {k: v for k, v in cp.items() if k != "strikes"},
        {**cp, "hold_left_ms": -1},
        {**cp, "phase": "dancing"},
    ):
        with pytest.raises(ValueError):
            e.from_checkpoint(bad)


def test_paused_and_hold_are_total():
    for phase in ("strike_hold", "paused"):
        for ev in (
            e.SpeechDone(),
            e.AnswerEnded(1),
            e.Decided("next"),
            e.BargeIn(),
            e.Restored(),
            e.Reconnected(),
            e.Disconnected(),
            e.Tick(),
        ):
            st = _listening()
            st.phase = phase
            e.step(PLAN, st, ev, 5000)
