"""AC-7.3 consistency across two runs, AC-7.4 weighted score over assessed criteria only."""

from app.eval.scoring import combine_runs, weighted_score

CRIT = [{"key": "a", "weight": 2}, {"key": "b", "weight": 1}, {"key": "c", "weight": 1}]


def _run(**scores):
    return [{"criterion": k, "score": v} for k, v in scores.items()]


def test_runs_within_one_point_are_high_confidence_and_averaged():
    out = combine_runs(_run(a=3, b=2, c=None), _run(a=4, b=2, c=None))
    assert out["a"] == {"score": 3.5, "confidence": "high", "runs": [3, 4]}
    assert out["b"]["score"] == 2 and out["b"]["confidence"] == "high"
    assert out["c"] == {"score": None, "confidence": "high", "runs": [None, None]}


def test_runs_more_than_one_point_apart_are_low_confidence():
    out = combine_runs(_run(a=1, b=2, c=2), _run(a=3, b=2, c=2))
    assert out["a"]["confidence"] == "low" and out["a"]["score"] == 2


def test_assessed_in_one_run_only_is_low_and_not_assessed():
    out = combine_runs(_run(a=3, b=2, c=2), _run(a=None, b=2, c=2))
    assert out["a"] == {"score": None, "confidence": "low", "runs": [3, None]}


def test_weighted_score_over_assessed_only():
    ws, n = weighted_score({"a": {"score": 4}, "b": {"score": 1}, "c": {"score": None}}, CRIT)
    assert ws == (2 * 4 + 1 * 1) / 3 and n == 2


def test_all_unassessed_gives_null():
    assert weighted_score(
        {"a": {"score": None}, "b": {"score": None}, "c": {"score": None}}, CRIT
    ) == (None, 0)


def test_missing_criterion_counts_as_unassessed():
    assert weighted_score({"a": {"score": 2}}, CRIT) == (2.0, 1)
