"""Two-run consistency (AC-7.3) and weighted score (AC-7.4). See DECISIONS: evaluation.

Assumptions: the final score is the mean of the two runs; a criterion assessed in only one
run is not assessed and low confidence.
"""


def combine_runs(run_a: list[dict], run_b: list[dict]) -> dict[str, dict]:
    a = {r["criterion"]: r.get("score") for r in run_a}
    b = {r["criterion"]: r.get("score") for r in run_b}
    out = {}
    for key in dict.fromkeys([*a, *b]):
        sa, sb = a.get(key), b.get(key)
        if sa is None or sb is None:
            out[key] = {
                "score": None,
                "confidence": "low" if sa != sb else "high",
                "runs": [sa, sb],
            }
        else:
            conf = "low" if abs(sa - sb) > 1 else "high"
            out[key] = {"score": (sa + sb) / 2, "confidence": conf, "runs": [sa, sb]}
    return out


def weighted_score(combined: dict[str, dict], criteria: list[dict]) -> tuple[float | None, int]:
    num = den = 0.0
    n = 0
    for c in criteria:
        s = (combined.get(c["key"]) or {}).get("score")
        if s is not None:
            w = float(c.get("weight", 1))
            num, den, n = num + w * s, den + w, n + 1
    return (num / den if den else None), n
