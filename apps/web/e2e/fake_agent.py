"""Fake agent: joins a LiveKit room, prints a candidate token, then each `incident` packet as one JSON line.

FAKE_AGENT_LIVE=1 (c3 e2e): also sets interviewer attributes, sends one caption, prints `control`
packets, shows a strike on "repeat" for 5 s and completes on "end"."""

import asyncio
import json
import os
import uuid

from livekit import api, rtc

LIVE = os.environ.get("FAKE_AGENT_LIVE") == "1"


def token(identity: str, room: str) -> str:
    grants = api.VideoGrants(room_join=True, room=room, can_update_own_metadata=True)
    key, secret = os.environ["LIVEKIT_API_KEY"], os.environ["LIVEKIT_API_SECRET"]
    return api.AccessToken(key, secret).with_identity(identity).with_grants(grants).to_jwt()


async def main() -> None:
    name = f"iv-e2e-{uuid.uuid4().hex[:8]}"
    room = rtc.Room()

    def on_data(pkt: rtc.DataPacket) -> None:
        if pkt.topic == "incident":
            print(json.dumps(json.loads(pkt.data)), flush=True)
        if pkt.topic == "control" and LIVE:
            msg = json.loads(pkt.data)
            print(json.dumps(msg), flush=True)
            asyncio.ensure_future(on_control(msg.get("action")))

    async def on_control(action: str) -> None:
        lp = room.local_participant
        if action == "repeat":
            strike = {"kind": "tab_hidden", "chance": 1, "seconds_left": 10}
            await lp.set_attributes({"strike": json.dumps(strike), "agent_state": "paused"})
            await asyncio.sleep(5)  # long enough to be seen over LiveKit Cloud under make load
            await lp.set_attributes({"strike": "", "agent_state": "speaking"})
        elif action == "end":
            await lp.set_attributes({"phase": "completed", "agent_state": "goodbye"})

    room.on("data_received", on_data)

    async def caption() -> None:  # each (re)joining candidate gets the greeting caption
        await asyncio.sleep(1.5)
        await room.local_participant.send_text("Hi Asha, I'm Vox.", topic="lk.transcription")

    if LIVE:
        room.on("participant_connected", lambda _p: asyncio.ensure_future(caption()))
    await room.connect(os.environ["LIVEKIT_URL"], token("agent", name))
    print(json.dumps({"token": token("candidate", name)}), flush=True)
    if LIVE:
        prompt = {"kind": "probe", "text": "Where would that state live with ten servers?"}
        attrs = {"agent_state": "speaking", "phase": "asking", "prompt": json.dumps(prompt)}
        await room.local_participant.set_attributes(attrs)
    await asyncio.sleep(float(os.environ.get("FAKE_AGENT_SECONDS", "25")))
    await room.disconnect()


asyncio.run(main())
