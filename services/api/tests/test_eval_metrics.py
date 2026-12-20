"""AC-7.7: a fixture interview produces the expected interview_metrics row.

Pure function over the rows the API reads, so this runs without a database.
"""

from app.eval.metrics import build_metrics

# One interview: agent asks q0, candidate answers with a long turn, agent replies,
# candidate answers a short one. e2e is present on 3 of 4 candidate turns.
TURNS = [
    {"seq": 1, "speaker": "agent", "text": "Tell me about latency.", "start_ms": 0, "end_ms": 2000},
    {
        "seq": 2,
        "speaker": "candidate",
        "text": "I cut p95 latency from nine hundred to two twenty by batching writes.",
        "start_ms": 2200,
        "end_ms": 9000,
        "q_index": 0,
    },
    {"seq": 3, "speaker": "agent", "text": "How did you batch?", "start_ms": 9500, "end_ms": 11000},
    {
        "seq": 4,
        "speaker": "candidate",
        "text": "Grouped writes every fifty ms.",
        "start_ms": 11300,
        "end_ms": 14000,
        "q_index": 0,
    },
]

TURN_METRICS = [
    {"seq": 2, "e2e_ms": 950, "words": 13},
    {"seq": 4, "e2e_ms": 2100, "words": 5},
]

EVENTS = [
    {"kind": "strike", "detail": {}},
    {"kind": "reconnect", "detail": {}},
]

STATE = {
    "checkpoint": {
        "strikes": 1,
        "probes_used": {"0": 1},
        "asked": [{"q_index": 0, "kind": "question"}, {"q_index": 0, "kind": "probe"}],
    }
}

PLANNED = [{"q_index": 0}, {"q_index": 1}, {"q_index": 2}]


def _m():
    return build_metrics(
        turns=TURNS,
        turn_metrics=TURN_METRICS,
        events=EVENTS,
        state=STATE,
        questions_planned=len(PLANNED),
        duration_s=900,
        active_ms=14000,
    )


def test_latency_percentiles():
    m = _m()
    assert m["e2e_p50_ms"] == 1525  # linear interpolation over [950, 2100]
    assert m["e2e_p95_ms"] == 2042


def test_over_budget_turns():
    # limit 2000 ms: only the 2100 turn is over
    assert _m()["over_budget_turns"] == 1


def test_talk_ratio_is_candidate_speech_over_total():
    m = _m()
    cand = (9000 - 2200) + (14000 - 11300)
    total = cand + (2000 - 0) + (11000 - 9500)
    assert m["talk_ratio"] == cand / total


def test_interruptions_counted_from_turns():
    turns = [
        *TURNS,
        {
            "seq": 5,
            "speaker": "agent",
            "text": "ok",
            "start_ms": 14100,
            "end_ms": 14200,
            "interrupted": True,
        },
    ]
    m = build_metrics(
        turns=turns,
        turn_metrics=TURN_METRICS,
        events=EVENTS,
        state=STATE,
        questions_planned=3,
        duration_s=900,
        active_ms=14200,
    )
    assert m["interruptions"] == 1


def test_events_and_strikes():
    m = _m()
    assert m["reconnects"] == 1
    assert m["strikes"] == 1


def test_questions_and_probes():
    m = _m()
    assert m["questions_planned"] == 3
    assert m["questions_asked"] == 1
    assert m["probes_total"] == 1


def test_answer_words_avg_and_wpm():
    m = _m()
    assert m["answer_words_avg"] == (13 + 5) / 2
    # words over candidate speech time
    cand_ms = (9000 - 2200) + (14000 - 11300)
    assert m["wpm"] == (18 * 60000) / cand_ms


def test_time_used_ratio():
    assert _m()["time_used_ratio"] == 14000 / (900 * 1000)


def test_empty_interview_gives_nulls_not_zeros():
    m = build_metrics(
        turns=[],
        turn_metrics=[],
        events=[],
        state={"checkpoint": {}},
        questions_planned=3,
        duration_s=900,
        active_ms=0,
    )
    assert m["e2e_p50_ms"] is None and m["e2e_p95_ms"] is None
    assert m["talk_ratio"] is None and m["wpm"] is None
    assert m["questions_asked"] == 0 and m["strikes"] == 0


def test_output_keys_match_the_table_columns():
    from app.eval.metrics import COLUMNS

    assert set(_m()) == set(COLUMNS)


def test_turn_without_a_metrics_row_does_not_crash_or_skew():
    """A candidate turn with no metrics row must not reach the percentile (None is unsortable)."""
    m = build_metrics(
        turns=TURNS,
        turn_metrics=[{"seq": 2, "e2e_ms": 950, "words": 13}],  # seq 4 has none
        events=EVENTS,
        state=STATE,
        questions_planned=3,
        duration_s=900,
        active_ms=14000,
    )
    assert m["e2e_p50_ms"] == 950 and m["e2e_p95_ms"] == 950
    assert m["over_budget_turns"] == 0
