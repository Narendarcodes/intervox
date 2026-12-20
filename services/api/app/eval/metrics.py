"""interview_metrics row (AC-7.7).

The formulas live in `services/agent/agent/metrics_math.py` and are covered by the
agent's tests, so this module only adapts rows to them. `metrics_math` is pure
standard library with no LiveKit import, so importing it here is safe; the path is
added once at import time and never mutated afterwards.
"""

import sys
from pathlib import Path

_AGENT = Path(__file__).resolve().parents[3] / "agent"
if str(_AGENT) not in sys.path:
    sys.path.insert(0, str(_AGENT))

from agent.metrics_math import (
    Turn,
    answer_words_avg,
    count_events,
    dead_air,
    over_budget,
    percentile,
    talk_ratio,
    time_used_ratio,
    wpm,
)

BUDGET_MS = 2000

COLUMNS = (
    "e2e_p50_ms",
    "e2e_p95_ms",
    "over_budget_turns",
    "talk_ratio",
    "dead_air_count",
    "dead_air_ms",
    "interruptions",
    "reconnects",
    "strikes",
    "questions_planned",
    "questions_asked",
    "probes_total",
    "criteria_covered",
    "answer_words_avg",
    "wpm",
    "time_used_ratio",
)


def _checkpoint(state: dict | None) -> dict:
    return (state or {}).get("checkpoint") or {}


def build_metrics(
    *,
    turns: list[dict],
    turn_metrics: list[dict],
    events: list[dict],
    state: dict | None,
    questions_planned: int,
    duration_s: int,
    active_ms: int,
) -> dict:
    """Every column of interview_metrics for one interview.

    Missing data stays None, never 0: a turn without a metric is not a fast turn.
    """
    cp = _checkpoint(state)
    ts = [
        Turn(
            speaker=t["speaker"],
            start_ms=t.get("start_ms") or 0,
            end_ms=t.get("end_ms") or 0,
            interrupted=bool(t.get("interrupted")),
            text=t.get("text") or "",
        )
        for t in turns
    ]

    by_seq = {m["seq"]: m for m in turn_metrics}
    # Only measured turns: a turn without a metric is not a fast turn, and None cannot
    # be sorted, so an unmeasured turn must never reach the percentile.
    e2es = []
    words = 0
    for t in turns:
        if t["speaker"] != "candidate":
            continue
        m = by_seq.get(t["seq"]) or {}
        if m.get("e2e_ms") is not None:
            e2es.append(m["e2e_ms"])
        words += len((t.get("text") or "").split())

    asked = cp.get("asked") or []
    questions_asked = sum(1 for a in asked if a.get("kind") == "question")
    probes_total = sum(1 for a in asked if a.get("kind") == "probe")
    strikes = cp.get("strikes") or 0
    cand_ms = sum(t.end_ms - t.start_ms for t in ts if t.speaker == "candidate")
    dead_count, dead_ms = dead_air(ts)

    covered = cp.get("criteria_covered")
    return {
        "e2e_p50_ms": None if percentile(e2es, 0.5) is None else round(percentile(e2es, 0.5)),
        "e2e_p95_ms": None if percentile(e2es, 0.95) is None else round(percentile(e2es, 0.95)),
        "over_budget_turns": over_budget(e2es, BUDGET_MS),
        "talk_ratio": talk_ratio(ts),
        "dead_air_count": dead_count,
        "dead_air_ms": dead_ms,
        "interruptions": sum(1 for t in ts if t.speaker == "agent" and t.interrupted),
        "reconnects": count_events([e["kind"] for e in events], "reconnect"),
        "strikes": strikes,
        "questions_planned": questions_planned,
        "questions_asked": questions_asked,
        "probes_total": probes_total,
        "criteria_covered": list(covered) if covered else None,
        "answer_words_avg": answer_words_avg(ts),
        "wpm": wpm(words, cand_ms),
        "time_used_ratio": time_used_ratio(active_ms, duration_s),
    }
