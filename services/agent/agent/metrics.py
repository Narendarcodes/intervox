"""turn_metrics rows (AC-4.7), one per candidate answer, from AgentSession events.

Times are monotonic ms from the worker clock. e2e = speech end (or, without a VAD
signal, the turn commit) -> first agent audio of the reply. The SDK skips EOUMetrics
when on_user_turn_completed raises StopResponse, so EOU is measured here; TTS first
byte comes from metrics_collected and planner time stands in for LLM TTFT (one
non-streamed call). No LiveKit import: unit-tested with fakes.
"""

from agent.metrics_math import e2e


class TurnMeter:
    def __init__(self):
        self._row = None  # the open row, for the latest candidate answer
        self._start = self._stop = None
        self._ready: list[dict] = []

    def user_started(self, t):
        self._flush()
        self._start, self._stop = t, None

    def user_stopped(self, t):
        self._stop = t

    def answer(self, turn_id, text, t):
        self._flush()
        stop = self._stop if self._stop is not None and self._stop <= t else None
        self._row = {
            "turn_id": turn_id,
            "eou_ms": None if stop is None else t - stop,
            "speech_ms": None if stop is None or self._start is None else stop - self._start,
            "words": len(text.split()),
            "_from": t if stop is None else stop,
        }
        self._start = self._stop = None

    def decided(self, ms):
        if self._row is not None:
            self._row["llm_ttft_ms"] = ms

    def on_metric(self, m):
        r = self._row
        if r is not None and "llm_ttft_ms" in r and getattr(m, "type", "") == "tts_metrics":
            r.setdefault("tts_ttfb_ms", round(m.ttfb * 1000))
            self._maybe_close()

    def agent_speaking(self, t):
        r = self._row
        if r is not None and "llm_ttft_ms" in r and "e2e_ms" not in r:
            r["e2e_ms"] = t - r["_from"]
            self._maybe_close()

    def _maybe_close(self):
        if {"e2e_ms", "tts_ttfb_ms"} <= set(self._row):
            self._flush()

    def _flush(self):
        r, self._row = self._row, None
        if r is None:
            return
        r.pop("_from")
        r.setdefault("llm_ttft_ms", None)
        r.setdefault("tts_ttfb_ms", None)
        if "e2e_ms" not in r:
            r["e2e_ms"] = e2e(r["eou_ms"], r["llm_ttft_ms"], r["tts_ttfb_ms"])
        self._ready.append(r)

    def drain(self) -> list[dict]:
        out, self._ready = self._ready, []
        return out
