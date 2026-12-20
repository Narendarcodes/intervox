// @vitest-environment jsdom
// AC-6.6: watchStrikes emits on/off for tab hidden, mic lost, camera lost; never on window blur.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { publishIncident, watchStrikes, type Incident, type StrikeKind } from "./strikes";

class FakeTrack extends EventTarget {
  readyState: MediaStreamTrackState = "live";
  muted = false;
}
class FakePermission extends EventTarget {
  state: PermissionState = "granted";
  set(s: PermissionState) {
    this.state = s;
    this.dispatchEvent(new Event("change"));
  }
}

let audio: FakeTrack, video: FakeTrack, perms: Record<string, FakePermission>, sent: Incident[];
let stop: () => void;
const kinds = () => sent.map((m) => `${m.kind}:${m.on}`);
const setHidden = (h: boolean) => {
  Object.defineProperty(document, "hidden", { value: h, configurable: true });
  document.dispatchEvent(new Event("visibilitychange"));
};

beforeEach(async () => {
  audio = new FakeTrack();
  video = new FakeTrack();
  perms = { microphone: new FakePermission(), camera: new FakePermission() };
  Object.defineProperty(navigator, "permissions", {
    value: { query: async ({ name }: { name: string }) => perms[name] },
    configurable: true,
  });
  sent = [];
  stop = watchStrikes(
    { audio: audio as unknown as MediaStreamTrack, video: video as unknown as MediaStreamTrack },
    (m) => sent.push(m),
  );
  await vi.waitFor(() => expect(perms.camera.state).toBe("granted"));
  await Promise.resolve();
});
afterEach(() => stop());

describe("watchStrikes", () => {
  it("tab hidden on and off, with a timestamp", () => {
    setHidden(true);
    setHidden(false);
    expect(kinds()).toEqual(["tab_hidden:true", "tab_hidden:false"]);
    expect(typeof sent[0].t).toBe("number");
  });

  it("does not fire on window blur", () => {
    window.dispatchEvent(new Event("blur"));
    expect(sent).toEqual([]);
  });

  it("mic and camera mute on and off", () => {
    audio.dispatchEvent(new Event("mute"));
    audio.dispatchEvent(new Event("unmute"));
    video.dispatchEvent(new Event("mute"));
    video.dispatchEvent(new Event("unmute"));
    expect(kinds()).toEqual(["mic_lost:true", "mic_lost:false", "camera_lost:true", "camera_lost:false"]);
  });

  it("track ended counts as lost, once", () => {
    video.dispatchEvent(new Event("ended"));
    video.dispatchEvent(new Event("mute"));
    expect(kinds()).toEqual(["camera_lost:true"]);
  });

  it("permission revoked and restored", async () => {
    await vi.waitFor(() => {
      perms.microphone.set("denied");
      expect(kinds()).toContain("mic_lost:true");
    });
    perms.microphone.set("granted");
    expect(kinds()).toEqual(["mic_lost:true", "mic_lost:false"]);
  });

  it("stops listening after cleanup", () => {
    stop();
    setHidden(true);
    audio.dispatchEvent(new Event("mute"));
    expect(sent).toEqual([]);
  });

  it("a deliberate mute is not an incident; unexpected loss still is", async () => {
    stop(); // replace the default watcher with one that knows about deliberate toggles
    const deliberate: Record<StrikeKind, boolean> = { tab_hidden: false, mic_lost: true, camera_lost: false };
    sent = [];
    stop = watchStrikes(
      { audio: audio as unknown as MediaStreamTrack, video: video as unknown as MediaStreamTrack },
      (m) => sent.push(m),
      { deliberate: (kind) => deliberate[kind] },
    );
    await Promise.resolve();
    audio.dispatchEvent(new Event("mute")); // candidate muted on purpose: suppressed
    expect(sent).toEqual([]);
    deliberate.mic_lost = false; // candidate unmutes
    audio.dispatchEvent(new Event("unmute"));
    expect(sent).toEqual([]); // state never went true, so nothing to clear
    audio.dispatchEvent(new Event("mute")); // now the loss is unexpected: it fires
    expect(kinds()).toEqual(["mic_lost:true"]);
    video.dispatchEvent(new Event("mute")); // camera was never deliberate
    expect(kinds()).toEqual(["mic_lost:true", "camera_lost:true"]);
  });
});

describe("publishIncident", () => {
  it("publishes JSON on the reliable incident topic", async () => {
    const publishData = vi.fn().mockResolvedValue(undefined);
    publishIncident({ localParticipant: { publishData } })({ kind: "tab_hidden", on: true, t: 1 });
    const [data, opts] = publishData.mock.calls[0];
    expect(JSON.parse(new TextDecoder().decode(data))).toEqual({ kind: "tab_hidden", on: true, t: 1 });
    expect(opts).toEqual({ topic: "incident", reliable: true });
  });
});
