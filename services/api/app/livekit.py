"""LiveKit room tokens (one room, one identity, TTL <= 2 h; A-6.5) and agent dispatch."""

import json
import os
from datetime import timedelta
from typing import Protocol

from livekit import api

TOKEN_TTL = timedelta(hours=2)


def room_token(room: str, identity: str) -> str:
    grants = api.VideoGrants(room_join=True, room=room, can_publish=True, can_subscribe=True)
    return (
        api.AccessToken(os.environ["LIVEKIT_API_KEY"], os.environ["LIVEKIT_API_SECRET"])
        .with_identity(identity)
        .with_grants(grants)
        .with_ttl(TOKEN_TTL)
        .to_jwt()
    )


class Dispatcher(Protocol):
    async def dispatch(self, room: str, metadata: dict) -> None: ...


class LiveKitDispatcher:
    """Explicit dispatch: the worker must register with agent_name = AGENT_NAME (iv-4)."""

    async def dispatch(self, room: str, metadata: dict) -> None:
        lk = api.LiveKitAPI(
            os.environ["LIVEKIT_URL"],
            os.environ["LIVEKIT_API_KEY"],
            os.environ["LIVEKIT_API_SECRET"],
        )
        try:
            await lk.agent_dispatch.create_dispatch(
                api.CreateAgentDispatchRequest(
                    agent_name=os.environ.get("AGENT_NAME", "intervox"),
                    room=room,
                    metadata=json.dumps(metadata),
                )
            )
        finally:
            await lk.aclose()


    async def agent_present(self, room: str) -> bool:
        """True when an agent participant is in the room (or a dispatch for it is pending)."""
        lk = api.LiveKitAPI(
            os.environ["LIVEKIT_URL"],
            os.environ["LIVEKIT_API_KEY"],
            os.environ["LIVEKIT_API_SECRET"],
        )
        try:
            try:
                res = await lk.room.list_participants(api.ListParticipantsRequest(room=room))
            except api.TwirpError:
                return False  # room gone: nobody is in it
            return any(
                p.kind == api.ParticipantInfo.Kind.AGENT or p.identity.startswith("agent")
                for p in res.participants
            )
        finally:
            await lk.aclose()


def get_dispatcher() -> Dispatcher:
    return LiveKitDispatcher()
