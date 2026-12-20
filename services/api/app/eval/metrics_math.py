# Copy of services/agent/agent/metrics_math.py, so the API image (built from
# services/api alone, as Render does) needs no agent code. Keep the two identical:
# tests/test_metrics_math_copy.py fails when they drift.
"""Pure metric formulas for interview_metrics (iv-5 §6). Standard library only."""

from dataclasses import dataclass
from itertools import pairwise


@dataclass(frozen=True)
class Turn:
    speaker: str  # agent | candidate
    start_ms: int
    end_ms: int
    interrupted: bool = False
    text: str = ""


def _ratio(a, b):
    return a / b if b else None


def percentile(xs, p):
    """Linear interpolation, same as Postgres percentile_cont."""
    if not xs:
        return None
    s = sorted(xs)
    pos = p * (len(s) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def e2e(eou, ttft, ttfb):
    return None if None in (eou, ttft, ttfb) else eou + ttft + ttfb


def over_budget(e2es, limit_ms=2000):
    return sum(1 for x in e2es if x is not None and x > limit_ms)


def _speech_ms(turns, speaker=None):
    return sum(t.end_ms - t.start_ms for t in turns if speaker in (None, t.speaker))


def talk_ratio(turns):
    return _ratio(_speech_ms(turns, "candidate"), _speech_ms(turns))


def dead_air(turns, gap_ms=3000, excluded_windows=()):
    """Silences longer than gap_ms between turns, after removing pause/strike windows."""
    count = total = 0
    s = sorted(turns, key=lambda t: t.start_ms)
    for a, b in pairwise(s):
        gap = b.start_ms - a.end_ms
        for w0, w1 in excluded_windows:
            gap -= max(0, min(b.start_ms, w1) - max(a.end_ms, w0))
        if gap > gap_ms:
            count, total = count + 1, total + gap
    return count, total


def interruptions(turns):
    return sum(1 for t in turns if t.speaker == "agent" and t.interrupted)


def count_events(events, prefix):
    return sum(1 for k in events if k.startswith(prefix))


def coverage(asked, planned):
    return _ratio(asked, planned)


def probes_per_question(probes, questions):
    return _ratio(probes, questions)


def answer_words_avg(turns):
    words = [len(t.text.split()) for t in turns if t.speaker == "candidate"]
    return _ratio(sum(words), len(words))


def wpm(words, speech_ms):
    return _ratio(words * 60000, speech_ms)


def time_used_ratio(active_ms, duration_s):
    return _ratio(active_ms, duration_s * 1000)


def weighted_score(scores, weights):
    """Σ(w·s) ÷ Σw over assessed criteria -> (score or None, assessed k, total n)."""
    done = {c: s for c, s in scores.items() if s is not None}
    w = sum(weights[c] for c in done)
    score = _ratio(sum(weights[c] * s for c, s in done.items()), w)
    return score, len(done), len(scores)


def consistency(run1, run2):
    """'low' where two runs differ by more than 1 point, or only one run assessed it."""
    out = {}
    for c in run1:
        a, b = run1[c], run2.get(c)
        same_null = (a is None) == (b is None)
        out[c] = "ok" if same_null and (a is None or abs(a - b) <= 1) else "low"
    return out
