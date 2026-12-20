// Strike signals for the live interview (spec iv-6). Window blur is deliberately ignored:
// only a hidden tab, a lost mic or a lost camera counts.
export type StrikeKind = "tab_hidden" | "mic_lost" | "camera_lost";
export type Incident = { kind: StrikeKind; on: boolean; t: number };
export type Media = { audio: MediaStreamTrack; video: MediaStreamTrack };

/** Structural slice of a LiveKit Room, so this module needs no LiveKit import. */
export type DataRoom = {
  localParticipant: {
    publishData(data: Uint8Array, opts: { topic: string; reliable: boolean }): Promise<void>;
  };
};

export function publishIncident(room: DataRoom): (m: Incident) => void {
  return (m) => {
    void room.localParticipant.publishData(new TextEncoder().encode(JSON.stringify(m)), {
      topic: "incident",
      reliable: true,
    });
  };
}

export function watchStrikes(
  media: Media,
  send: (m: Incident) => void,
  opts?: { deliberate?: (kind: StrikeKind) => boolean },
): () => void {
  const state: Record<StrikeKind, boolean> = { tab_hidden: false, mic_lost: false, camera_lost: false };
  const cleanups: Array<() => void> = [];
  let active = true;

  const emit = (kind: StrikeKind, on: boolean) => {
    if (!active || state[kind] === on) return;
    // A mute the candidate toggled on purpose is not an incident; only unexpected loss is.
    if (opts?.deliberate?.(kind)) return;
    state[kind] = on;
    send({ kind, on, t: Date.now() });
  };
  const listen = (target: EventTarget, event: string, fn: () => void) => {
    target.addEventListener(event, fn);
    cleanups.push(() => target.removeEventListener(event, fn));
  };

  listen(document, "visibilitychange", () => emit("tab_hidden", document.hidden));

  const tracks: Array<[MediaStreamTrack, StrikeKind, PermissionName]> = [
    [media.audio, "mic_lost", "microphone" as PermissionName],
    [media.video, "camera_lost", "camera" as PermissionName],
  ];
  for (const [track, kind, perm] of tracks) {
    let ended = false;
    listen(track, "ended", () => {
      ended = true;
      emit(kind, true);
    });
    listen(track, "mute", () => emit(kind, true));
    listen(track, "unmute", () => !ended && emit(kind, false));
    navigator.permissions
      ?.query({ name: perm })
      .then((status) => {
        if (!active) return;
        listen(status, "change", () => emit(kind, status.state === "denied" || ended));
      })
      .catch(() => undefined); // Firefox and Safari may not expose camera/microphone here
  }

  return () => {
    active = false;
    cleanups.forEach((c) => c());
  };
}
