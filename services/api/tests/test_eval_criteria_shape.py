"""Regression: a role created by the UI must be scorable.

POST /roles stores criteria as `{id, name, weight, anchors}` (what the role builder
sends), but the evaluator keys on `key`. That mismatch made every UI-built role
unscorable with `TypeError: string indices must be integers`. These tests pin the
adapter so it cannot come back.
"""

import json

from app.eval.pipeline import criteria_for_eval
from app.eval.score import score_interview

UI_ROLE = [
    {
        "id": "c1",
        "name": "Performance",
        "description": "",
        "weight": 2,
        "anchors": ["", "", "", ""],
    },
    {"id": "c2", "name": "Design", "description": "", "weight": 1, "anchors": ["", "", "", ""]},
    {"id": "c3", "name": "Ownership", "description": "", "weight": 1, "anchors": ["", "", "", ""]},
]

TURNS = {1: "I cut p95 latency from 900 ms to 220 ms by batching writes."}


def fake(_messages):
    return json.dumps(
        {
            "scores": [
                {
                    "criterion": "c1",
                    "score": 3,
                    "confidence": "high",
                    "rationale": "Concrete reduction.",
                    "evidence": [{"turn_seq": 1, "quote": "batching writes"}],
                }
            ],
            "summary": "",
        }
    )


def test_ui_criteria_are_translated_to_evaluator_keys():
    out = criteria_for_eval(UI_ROLE)
    assert [c["key"] for c in out] == ["c1", "c2", "c3"]
    assert out[0]["name"] == "Performance" and out[0]["weight"] == 2


def test_already_keyed_criteria_pass_through():
    keyed = [{"key": "perf", "name": "Performance", "weight": 2}]
    assert criteria_for_eval(keyed)[0]["key"] == "perf"


def test_entry_without_id_or_key_is_dropped_not_crashed():
    assert criteria_for_eval([{"name": "no id"}]) == []


def test_empty_criteria_is_empty_not_an_error():
    assert criteria_for_eval(None) == [] and criteria_for_eval([]) == []


def test_ui_shaped_role_can_be_scored():
    """The whole point: the pipeline's translated criteria must not raise."""
    out = score_interview(criteria_for_eval(UI_ROLE), TURNS, call=fake, end_reason="completed")
    assert [s["criterion"] for s in out["scores"]] == ["c1", "c2", "c3"]
    assert next(s for s in out["scores"] if s["criterion"] == "c1")["score"] == 3
    assert out["weighted_score"] == 3.0 and out["assessed_count"] == 1
