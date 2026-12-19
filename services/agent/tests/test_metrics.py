"""TurnMeter builds one turn_metrics row per answer (AC-4.7)."""

from types import SimpleNamespace as NS

from agent.metrics import TurnMeter

TTS = NS(type="tts_metrics", ttfb=0.81)


def test_full_turn_measured_from_speech_end():
    m = TurnMeter()
    m.user_started(1000)
    m.user_stopped(4000)
    m.answer(7, "I built a queue in Go", 4600)
    m.decided(530)
    m.agent_speaking(6100)
    assert m.drain() == []  # waits for the TTS first byte
    m.on_metric(TTS)
    assert m.drain() == [
        {
            "turn_id": 7,
            "eou_ms": 600,
            "speech_ms": 3000,
            "words": 6,
            "llm_ttft_ms": 530,
            "tts_ttfb_ms": 810,
            "e2e_ms": 2100,
        }
    ]


def test_without_vad_signal_e2e_runs_from_commit():
    m = TurnMeter()
    m.answer(1, "yes", 500)
    m.decided(400)
    m.on_metric(TTS)
    m.agent_speaking(1700)
    (row,) = m.drain()
    assert (row["eou_ms"], row["speech_ms"], row["e2e_ms"]) == (None, None, 1200)


def test_ignores_events_before_decide_and_other_metrics():
    m = TurnMeter()
    m.on_metric(TTS)  # greeting, no answer yet
    m.agent_speaking(10)
    m.decided(5)
    m.answer(2, "a b", 100)
    m.on_metric(TTS)  # before decide
    m.on_metric(NS(type="stt_metrics"))
    m.agent_speaking(200)
    assert m.drain() == []
    m.decided(50)
    m.on_metric(NS(type="tts_metrics", ttfb=0.1))
    m.on_metric(NS(type="tts_metrics", ttfb=0.9))  # second say keeps the first byte
    m.agent_speaking(400)
    assert m.drain()[0]["tts_ttfb_ms"] == 100


def test_open_row_flushes_on_next_answer_with_summed_e2e():
    m = TurnMeter()
    m.user_started(0)
    m.user_stopped(1000)
    m.answer(3, "one", 1200)
    m.decided(300)
    m.on_metric(TTS)  # speech start never seen (barged in)
    m.user_started(2000)
    m.user_stopped(1500)  # after the commit at 1400, so not this answer's speech end
    m.answer(4, "two", 1400)
    rows = m.drain()
    assert rows[0]["turn_id"] == 3
    assert rows[0]["e2e_ms"] == 200 + 300 + 810
    m.decided(1)
    m.user_started(5000)  # flushes 4 with e2e unknown
    assert m.drain()[0]["e2e_ms"] is None
