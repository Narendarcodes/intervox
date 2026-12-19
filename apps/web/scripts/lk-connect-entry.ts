// Browser bundle for the AC-6.8 smoke: connect with the token the join API returned.
import { Room } from "livekit-client";

async function lkConnect(url: string, token: string): Promise<string> {
  const room = new Room();
  await room.connect(url, token);
  const out = `${room.state} room=${room.name} as=${room.localParticipant.identity}`;
  await room.disconnect();
  return out;
}

(window as unknown as { lkConnect: typeof lkConnect }).lkConnect = lkConnect;
