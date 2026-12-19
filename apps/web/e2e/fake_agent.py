"""AC-6.7 fake agent: joins a LiveKit room, prints a candidate token, then each `incident` packet as one JSON line."""

import asyncio
import json
import os
import uuid

from livekit import api, rtc


def token(identity: str, room: str) -> str:
    grants = api.VideoGrants(room_join=True, room=room)
    key, secret = os.environ["LIVEKIT_API_KEY"], os.environ["LIVEKIT_API_SECRET"]
    return (
        api.AccessToken(key, secret)
        .with_identity(identity)
        .with_grants(grants)
        .to_jwt()
    )


async def main() -> None:
    name = f"iv-e2e-{uuid.uuid4().hex[:8]}"
    room = rtc.Room()

    def on_data(pkt: rtc.DataPacket) -> None:
        if pkt.topic == "incident":
            print(json.dumps(json.loads(pkt.data)), flush=True)

    room.on("data_received", on_data)
    await room.connect(os.environ["LIVEKIT_URL"], token("agent", name))
    print(json.dumps({"token": token("candidate", name)}), flush=True)
    await asyncio.sleep(float(os.environ.get("FAKE_AGENT_SECONDS", "25")))
    await room.disconnect()


asyncio.run(main())
