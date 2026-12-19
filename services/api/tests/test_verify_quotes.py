"""AC-7.1: every stored quote is an exact substring of its cited turn, else the score is null."""

from app.eval.verify import verify_criterion, verify_quotes

TURNS = {3: "I cut p95 latency from 900 ms to 220 ms by batching writes.", 5: "We used Redis."}


def test_exact_quote_passes():
    ok, bad = verify_quotes([{"turn_seq": 3, "quote": "batching writes"}], TURNS)
    assert ok == [{"turn_seq": 3, "quote": "batching writes"}] and bad == []


def test_outer_whitespace_trimmed_inner_must_match():
    ok, _ = verify_quotes([{"turn_seq": 3, "quote": "  batching writes "}], TURNS)
    assert ok == [{"turn_seq": 3, "quote": "batching writes"}]
    _, bad = verify_quotes([{"turn_seq": 3, "quote": "batching  writes"}], TURNS)
    assert len(bad) == 1


def test_wrong_turn_fails():
    _, bad = verify_quotes([{"turn_seq": 5, "quote": "batching writes"}], TURNS)
    assert len(bad) == 1


def test_fabricated_and_empty_fail():
    _, bad = verify_quotes(
        [
            {"turn_seq": 3, "quote": "I led a team of 40"},
            {"turn_seq": 3, "quote": "  "},
            {"turn_seq": 99, "quote": "Redis"},
        ],
        TURNS,
    )
    assert len(bad) == 3


def test_criterion_score_nulled_on_any_bad_quote_and_only_good_quotes_kept():
    c = {
        "criterion": "perf",
        "score": 4,
        "evidence": [
            {"turn_seq": 3, "quote": "batching writes"},
            {"turn_seq": 3, "quote": "made up"},
        ],
    }
    out = verify_criterion(c, TURNS)
    assert out["score"] is None
    assert out["evidence"] == [{"turn_seq": 3, "quote": "batching writes"}]
    assert out["unverified"] == 1


def test_criterion_needs_at_least_one_quote():
    assert verify_criterion({"criterion": "x", "score": 3, "evidence": []}, TURNS)["score"] is None


def test_verified_criterion_keeps_score():
    out = verify_criterion(
        {"criterion": "x", "score": 3, "evidence": [{"turn_seq": 5, "quote": "Redis"}]}, TURNS
    )
    assert out["score"] == 3 and out["unverified"] == 0


def test_out_of_scale_score_is_null():
    ev = [{"turn_seq": 5, "quote": "Redis"}]
    assert verify_criterion({"criterion": "x", "score": 5, "evidence": ev}, TURNS)["score"] is None
    assert verify_criterion({"criterion": "x", "score": 0, "evidence": ev}, TURNS)["score"] is None
