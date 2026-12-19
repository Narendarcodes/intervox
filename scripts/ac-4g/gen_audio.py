"""Answer WAVs for the iv-4g live run: Gnani TTS (key from env), flite fallback. 48 kHz mono."""

import asyncio
import os
import subprocess
import sys
import wave

import aiohttp
from livekit.plugins import gnani

TEXTS = {
    "repeat": "Sorry, could you repeat the question?",
    "a1": "I built an order service. It used Postgres and it worked fine.",
    "probe": "We hit five thousand orders a minute, so I put a Redis cache in front of the reads,"
    " moved writes onto a Kafka queue, and partitioned the orders table by month."
    " Latency dropped from eight hundred to about ninety milliseconds.",
    "a2": "First I check the slow query log and run explain analyze to read the plan."
    " Usually it is a sequential scan, so I add a composite index on the filter columns,"
    " check the row estimates again, and confirm the fix with a load test before rollout.",
    "gen": "I would measure first, fix the biggest bottleneck, and keep a rollback ready.",
}
TRIM = "silenceremove=start_periods=1:start_threshold=-40dB"


async def gnani_wav(s, text, path):
    tts = gnani.TTS(api_key=os.environ["GNANI_API_KEY"], language="en-IN")
    tts._session = s
    pcm, sr = bytearray(), 16000
    async for ev in tts.synthesize(text):
        pcm += bytes(ev.frame.data)
        sr = ev.frame.sample_rate
    with wave.open(path, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(sr)
        w.writeframes(bytes(pcm))


async def main(out):
    os.makedirs(out, exist_ok=True)
    async with aiohttp.ClientSession() as s:
        for name, text in TEXTS.items():
            raw = f"{out}/{name}.src.wav"
            try:
                await gnani_wav(s, text, raw)
                src = ["-i", raw]
                how = "gnani"
            except Exception as exc:  # noqa: BLE001 - fall back, report the class only
                src = ["-f", "lavfi", "-i", f"flite=text='{text}'"]
                how = f"flite ({type(exc).__name__})"
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", *src, "-af", TRIM, "-ar", "48000",
                 "-ac", "1", f"{out}/{name}.wav"], check=True)
            print(name, how)


asyncio.run(main(sys.argv[1]))
