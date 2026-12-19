"""AC-5.9: metrics_math against hand-computed fixtures; empty inputs return None."""

from pytest import approx

from agent import metrics_math as m
from agent.metrics_math import Turn

# agent 0-4000 (interrupted), candidate 5000-15000 (5 words), gap 4000, agent 19000-21000,
# candidate 21500-29500 (3 words)
TURNS = [
    Turn("agent", 0, 4000, interrupted=True),
    Turn("candidate", 5000, 15000, text="one two three four five"),
    Turn("agent", 19000, 21000),
    Turn("candidate", 21500, 29500, text="a b c"),
]


def test_percentile_matches_postgres_percentile_cont():
    # Values from PG16: percentile_cont over {100,200,400,800}.
    xs = [800, 100, 400, 200]
    assert m.percentile(xs, 0.5) == approx(300)
    assert m.percentile(xs, 0.95) == approx(740)
    assert m.percentile(xs, 0.9) == approx(680)
    assert m.percentile([1500], 0.95) == 1500
    assert m.percentile([], 0.5) is None


def test_e2e_and_over_budget():
    assert m.e2e(400, 600, 300) == 1300
    assert m.e2e(400, None, 300) is None
    assert m.over_budget([1999, 2000, 2001, None, 3500]) == 2
    assert m.over_budget([]) == 0


def test_talk_ratio():
    assert m.talk_ratio(TURNS) == approx(18000 / 24000)
    assert m.talk_ratio([]) is None


def test_dead_air_excludes_pause_windows():
    # gaps: 1000, 4000, 500 -> one gap > 3 s
    assert m.dead_air(TURNS) == (1, 4000)
    # a pause 15000-18000 leaves 1000 ms of that gap -> no dead air
    assert m.dead_air(TURNS, excluded_windows=[(15000, 18000)]) == (0, 0)
    assert m.dead_air([]) == (0, 0)


def test_counts():
    assert m.interruptions(TURNS) == 1
    events = ["reconnect", "strike_tab_hidden", "strike_fixed", "reconnect"]
    assert m.count_events(events, "reconnect") == 2
    assert m.count_events(events, "strike_") == 2


def test_ratios_and_averages():
    assert m.coverage(4, 5) == approx(0.8)
    assert m.coverage(0, 0) is None
    assert m.probes_per_question(3, 4) == approx(0.75)
    assert m.probes_per_question(3, 0) is None
    assert m.answer_words_avg(TURNS) == approx(4)
    assert m.answer_words_avg(TURNS[:1]) is None
    assert m.wpm(150, 60000) == approx(150)
    assert m.wpm(10, 0) is None
    assert m.time_used_ratio(450000, 900) == approx(0.5)
    assert m.time_used_ratio(1, 0) is None


def test_weighted_score_over_assessed_only():
    scores = {"design": 4, "coding": 2, "comm": None}
    weights = {"design": 3, "coding": 1, "comm": 5}
    assert m.weighted_score(scores, weights) == (approx(3.5), 2, 3)
    assert m.weighted_score({"a": None}, {"a": 1}) == (None, 0, 1)
    assert m.weighted_score({}, {}) == (None, 0, 0)


def test_consistency_low_when_more_than_one_point_apart():
    r1 = {"a": 4, "b": 2, "c": None, "d": 3}
    r2 = {"a": 3, "b": 4, "c": None, "d": None}
    assert m.consistency(r1, r2) == {"a": "ok", "b": "low", "c": "ok", "d": "low"}
