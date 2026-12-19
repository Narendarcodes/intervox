"""iv-4g candidate: a LiveKit client that speaks WAV answers into the real room.

Measures barge-in (our speech onset -> agent audio stops), kills the worker mid-answer
and rejoins (AC-4.3). Logs JSON lines to $OUT/run.jsonl. No keys in files: the join
token comes from the API, the dispatch fallback reads LIVEKIT_* from the env.
"""

import array
import asyncio
import json
import math
import os
import subprocess
import sys
import time
import urllib.request
import wave

from livekit import api, rtc

OUT, API, TOKEN = sys.argv[1], sys.argv[2], sys.argv[3]
SR, FR = 48000, 480
T0 = time.monotonic()
LOG = open(f"{OUT}/run.jsonl", "a")  # noqa: SIM115


def now():
    return time.monotonic()


def log(ev, **kw):
    rec = {"t": round(now() - T0, 3), "ev": ev, **kw}
    LOG.write(json.dumps(rec) + "\n")
    LOG.flush()
    print(json.dumps(rec), flush=True)


def wav(name):
    with wave.open(f"{OUT}/audio/{name}.wav") as w:
        return w.readframes(w.getnframes())


class Cand:
    def __init__(self):
        self.attrs, self.loud_since, self.last_loud = {}, None, 0.0
        self.buf, self.spoke, self.done = b"", None, asyncio.Event()
        self.agent_seen = asyncio.Event()

    async def connect(self, token):
        self.room = rtc.Room()
        self.room.on("participant_attributes_changed", self._attrs)
        self.room.on("track_subscribed", self._track)
        self.room.on("participant_connected", self._joined)
        self.room.on("participant_disconnected", lambda p: log("left", who=p.identity))
        await self.room.connect(os.environ["LIVEKIT_URL"], token)
        self.src = rtc.AudioSource(SR, 1, queue_size_ms=40)
        tr = rtc.LocalAudioTrack.create_audio_track("mic", self.src)
        opts = rtc.TrackPublishOptions(source=rtc.TrackSource.SOURCE_MICROPHONE)
        await self.room.local_participant.publish_track(tr, opts)
        self.feed = asyncio.create_task(self._feeder())
        for p in self.room.remote_participants.values():
            self._joined(p)

    def _is_agent(self, p):
        return p.kind == rtc.ParticipantKind.PARTICIPANT_KIND_AGENT or p.identity.startswith("agent")

    def _joined(self, p):
        if self._is_agent(p):
            log("agent_joined", who=p.identity)
            self.attrs.update(p.attributes)
            self.agent_seen.set()

    def _attrs(self, changed, p):
        if self._is_agent(p):
            self.attrs.update(p.attributes)
            log("attrs", **changed)

    def _track(self, track, _pub, p):
        if track.kind == rtc.TrackKind.KIND_AUDIO and self._is_agent(p):
            asyncio.create_task(self._listen(track))

    async def _listen(self, track):
        async for ev in rtc.AudioStream(track, sample_rate=SR, num_channels=1):
            a = array.array("h", bytes(ev.frame.data))
            rms = math.sqrt(sum(x * x for x in a) / max(len(a), 1))
            t = now()
            if rms > 300:
                if t - self.last_loud > 0.25:
                    self.loud_since = t
                self.last_loud = t

    async def _feeder(self):
        silence = bytes(FR * 2)
        while True:
            if self.buf:
                chunk, self.buf = self.buf[: FR * 2], self.buf[FR * 2 :]
                if self.spoke is None:
                    self.spoke = now()
                if not self.buf:
                    self.done.set()
                chunk = chunk.ljust(FR * 2, b"\0")
            else:
                chunk = silence
            await self.src.capture_frame(rtc.AudioFrame(chunk, SR, 1, FR))

    async def say(self, name, wait=True):
        self.spoke, self.done = None, asyncio.Event()
        self.buf = wav(name)
        while self.spoke is None:
            await asyncio.sleep(0.002)
        log("said", clip=name)
        if wait:
            await self.done.wait()
        return self.spoke

    def speaking(self):
        return now() - self.last_loud < 0.25

    async def wait_speaking(self, secs=1.0, cap=40):
        end = now() + cap
        while now() < end:
            if self.speaking() and self.loud_since and now() - self.loud_since >= secs:
                return True
            await asyncio.sleep(0.01)
        return False

    async def wait_quiet(self, secs=1.5, cap=60):
        end = now() + cap
        while now() < end:
            if now() - self.last_loud >= secs and self.attrs.get("agent_state") != "speaking":
                return True
            await asyncio.sleep(0.05)
        return False


async def barge(c, tries):
    if not await c.wait_speaking(1.0):
        log("barge_skip", why="agent not speaking")
        return
    t0 = await c.say("repeat", wait=False)
    end = now() + 6
    while now() < end and now() - c.last_loud < 0.6:
        await asyncio.sleep(0.005)
    stopped = now() - c.last_loud >= 0.6
    ms = round((c.last_loud - t0) * 1000) if stopped else None
    tries.append(ms)
    log("barge", ms=ms, stopped=stopped, under_300=bool(ms is not None and ms < 300))
    await c.done.wait()


LIVE = {"greeting", "asking", "listening", "deciding", "strike_hold", "paused", "waiting", None}


async def kill_and_rejoin(c, qi):
    await c.say("a2", wait=False)
    await asyncio.sleep(2.0)
    subprocess.run(["pkill", "-f", "agent.main start"], check=False)
    log("worker_killed", q_index=qi)
    await c.done.wait()
    subprocess.Popen(["bash", "-c", os.environ["WORKER_CMD"]], start_new_session=True)
    await c.room.disconnect()
    c.feed.cancel()
    c.agent_seen = asyncio.Event()
    j = join_token()
    await c.connect(j["token"])
    log("rejoined", room=j["room"])
    try:
        await asyncio.wait_for(c.agent_seen.wait(), 45)
        log("redispatch", how="automatic")
    except TimeoutError:
        lk = api.LiveKitAPI(os.environ["LIVEKIT_URL"].replace("ws", "http", 1))
        req = api.CreateAgentDispatchRequest(agent_name="intervox", room=j["room"])
        await lk.agent_dispatch.create_dispatch(req)
        await lk.aclose()
        log("redispatch", how="manual CreateAgentDispatch")
        await asyncio.wait_for(c.agent_seen.wait(), 45)


def join_token():
    req = urllib.request.Request(f"{API}/i/{TOKEN}/join", method="POST")
    return json.load(urllib.request.urlopen(req))


async def main():
    c, tries = Cand(), []
    j = join_token()
    await c.connect(j["token"])
    log("joined", room=j["room"])
    await asyncio.wait_for(c.agent_seen.wait(), 30)
    killed, barged = False, {}
    deadline = now() + 210
    while now() < deadline:
        if not await c.wait_speaking(0.8, cap=30):
            log("no_agent_speech", phase=c.attrs.get("phase"))
            if c.attrs.get("phase") not in LIVE:
                break
            continue
        prompt = json.loads(c.attrs.get("prompt") or "{}")
        kind, text = prompt.get("kind"), prompt.get("text", "")
        if kind in ("question", "probe") and len(tries) < 8 and barged.get(text, 0) < 3:
            barged[text] = barged.get(text, 0) + 1
            await barge(c, tries)
            continue  # "repeat" makes the agent ask the same prompt again
        await c.wait_quiet()
        phase, qi = c.attrs.get("phase"), c.attrs.get("q_index")
        log("turn", kind=kind, phase=phase, q_index=qi)
        if phase not in LIVE:
            break
        if phase != "listening":
            continue
        if kind == "probe":
            await c.say("probe")
        elif qi in (None, "0"):
            await c.say("a1")
        elif killed:
            await c.say("gen")
        else:
            await kill_and_rejoin(c, qi)
            killed = True
    ok = [m for m in tries if m is not None]
    log("summary", barge_tries=tries, under_300=sum(m < 300 for m in ok), killed=killed)
    await asyncio.sleep(3)
    await c.room.disconnect()


asyncio.run(main())
