"""Quote verification (AC-7.1, M4).

Assumption: a quote is trimmed at the ends, then must appear verbatim (case and inner
whitespace included) in the candidate turn it cites. Any unverifiable quote nulls the
criterion's score; only verified quotes are kept, so every stored quote is exact.
"""

SCALE = 4


def verify_quotes(evidence: list[dict], turns: dict[int, str]) -> tuple[list[dict], list[dict]]:
    ok, bad = [], []
    for e in evidence:
        quote = str(e.get("quote", "")).strip()
        text = turns.get(e.get("turn_seq"))
        if quote and text is not None and quote in text:
            ok.append({"turn_seq": e["turn_seq"], "quote": quote})
        else:
            bad.append(e)
    return ok, bad


def verify_criterion(result: dict, turns: dict[int, str], scale: int = SCALE) -> dict:
    ok, bad = verify_quotes(result.get("evidence") or [], turns)
    score = result.get("score")
    valid = isinstance(score, int) and not isinstance(score, bool) and 1 <= score <= scale
    keep = valid and ok and not bad
    return {**result, "score": score if keep else None, "evidence": ok, "unverified": len(bad)}
