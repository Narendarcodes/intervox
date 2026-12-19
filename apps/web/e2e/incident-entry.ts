// Browser bundle for AC-6.7: real livekit-client Room + lib/strikes, driven by Chromium's fake media.
import { Room } from "livekit-client";
import { publishIncident, watchStrikes } from "../lib/strikes";

async function start(url: string, token: string): Promise<void> {
  const room = new Room();
  await room.connect(url, token);
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: true });
  const [audio] = stream.getAudioTracks();
  const [video] = stream.getVideoTracks();
  watchStrikes({ audio, video }, publishIncident(room));
  Object.defineProperty(document, "hidden", { configurable: true, get: () => true });
  document.dispatchEvent(new Event("visibilitychange"));
  video.dispatchEvent(new Event("ended"));
}

(window as unknown as { __iv: { start: typeof start } }).__iv = { start };
