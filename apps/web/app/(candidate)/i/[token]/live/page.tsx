"use client";

import "../../../../live.css";

import { Room, RoomEvent, Track, type Participant, type RemoteTrack } from "livekit-client";
import { useRouter } from "next/navigation";
import { use, useEffect, useRef, useState, type CSSProperties } from "react";

import { getInvite, minutes, type Invite, type Join } from "@/lib/api";
import { Icon } from "@/lib/icons";
import {
  chipFor,
  clock,
  control,
  ENDED,
  enterFullscreen,
  MAX_STRIKES,
  parsePrompt,
  parseStrike,
  STRIKE_COPY,
  STRIKE_WINDOW_S,
  tileFor,
} from "@/lib/live";
import { publishIncident, watchStrikes, type StrikeKind } from "@/lib/strikes";

const REJOIN_S = 600;
const isAgent = (p: Participant) => p.isAgent || p.identity.startsWith("agent");

export default function LivePage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = use(params);
  const router = useRouter();
  const [invite, setInvite] = useState<Invite | null>(null);
  const [attrs, setAttrs] = useState<Record<string, string>>({});
  const [lost, setLost] = useState<Record<StrikeKind, boolean>>({ tab_hidden: false, mic_lost: false, camera_lost: false });
  const [dropped, setDropped] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [now, setNow] = useState(() => Date.now());
  const [started, setStarted] = useState<number | null>(null);
  const [agentHere, setAgentHere] = useState(false);
  const [micOn, setMicOn] = useState(true);
  const [camOn, setCamOn] = useState(true);
  const [strikeAt, setStrikeAt] = useState(0);
  const room = useRef<Room | null>(null);
  const self = useRef<HTMLVideoElement>(null);
  // User-toggled mutes are deliberate, not incidents: the strike watcher asks this ref.
  const deliberate = useRef<Record<StrikeKind, boolean>>({ tab_hidden: false, mic_lost: false, camera_lost: false });

  useEffect(() => {
    getInvite(token).then(setInvite).catch(() => undefined);
    const id = setInterval(() => setNow(Date.now()), 250);
    return () => clearInterval(id);
  }, [token]);

  // Fullscreen fallback for reloads and direct links: the first interaction on this page
  // enters fullscreen (browsers require a gesture). Once per page load; Esc still works.
  useEffect(() => {
    if (document.fullscreenElement) return;
    const enter = () => {
      enterFullscreen();
      window.removeEventListener("pointerdown", enter);
    };
    window.addEventListener("pointerdown", enter);
    return () => window.removeEventListener("pointerdown", enter);
  }, []);

  useEffect(() => {
    const raw = sessionStorage.getItem(`iv:${token}`);
    if (!raw) return router.replace(`/i/${token}/check`);
    const j: Join = JSON.parse(raw);
    const r = new Room();
    room.current = r;
    let stopStrikes = () => {};
    let stream: MediaStream | null = null;
    let cancelled = false;
    const agentAttrs = (p: Participant) => isAgent(p) && setAttrs({ ...p.attributes });
    let agentResolve: () => void = () => {};
    const agentIn = new Promise<void>((res) => (agentResolve = res));
    const agentJoined = (p: Participant) => {
      if (!isAgent(p)) return;
      agentResolve();
      agentAttrs(p);
      setAgentHere(true);
      setStarted((s) => s ?? Date.now()); // the clock starts when Vox joins, not on page load
    };
    r.on(RoomEvent.ParticipantAttributesChanged, (_c, p) => agentAttrs(p))
      .on(RoomEvent.ParticipantConnected, agentJoined)
      .on(RoomEvent.ParticipantDisconnected, (p) => isAgent(p) && setAgentHere(false))
      .on(RoomEvent.TrackSubscribed, (t: RemoteTrack) => {
        if (t.kind === Track.Kind.Audio) document.body.appendChild(t.attach());
      })
      .on(RoomEvent.TrackUnsubscribed, (t) => t.detach().forEach((el) => el.remove()))
      .on(RoomEvent.Reconnecting, () => setDropped(Date.now()))
      .on(RoomEvent.Reconnected, () => setDropped(null))
      .on(RoomEvent.Disconnected, () => !cancelled && setDropped((d) => d ?? Date.now()));
    (async () => {
      try {
        stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: true });
        if (cancelled) return;
        if (self.current) self.current.srcObject = stream;
        await r.connect(j.livekit_url, j.token);
        // Vox joins first: the candidate's mic and camera go live only once the agent is in the room
        r.remoteParticipants.forEach(agentJoined);
        await Promise.race([
          agentIn,
          new Promise((_, rej) => setTimeout(() => rej(new Error("agent did not join")), 60000)),
        ]);
        if (cancelled) return;
        const [audio] = stream.getAudioTracks();
        const [video] = stream.getVideoTracks();
        await r.localParticipant.publishTrack(audio, { source: Track.Source.Microphone });
        await r.localParticipant.publishTrack(video, { source: Track.Source.Camera });
        const send = publishIncident(r);
        stopStrikes = watchStrikes(
          { audio, video },
          (m) => {
            setLost((l) => ({ ...l, [m.kind]: m.on }));
            send(m);
          },
          { deliberate: (kind) => deliberate.current[kind] },
        );
        r.remoteParticipants.forEach(agentJoined);
        void r.startAudio();
      } catch {
        if (!cancelled) setError("We couldn't connect you to the interview. Check your connection, then reload this page.");
      }
    })();
    return () => {
      cancelled = true;
      stopStrikes();
      void r.disconnect();
      stream?.getTracks().forEach((t) => t.stop());
    };
  }, [token, router]);

  useEffect(() => setStrikeAt(Date.now()), [attrs.strike]);

  const say = (action: "repeat" | "end") =>
    void room.current?.localParticipant.publishData(control(action), { topic: "control", reliable: true });

  // End works even if Vox never answers: tell the agent, then leave the room ourselves.
  const [endedHere, setEndedHere] = useState(false);
  const endNow = () => {
    if (endedHere) return;
    setEndedHere(true);
    say("end");
    setTimeout(() => {
      const r = room.current;
      r?.localParticipant.trackPublications.forEach((p) => p.track?.stop());
      void r?.disconnect();
    }, 1500);
  };

  /** Mic/camera on-off. A deliberate toggle is not an incident (no strike); unexpected loss still is. */
  const toggle = (kind: "mic" | "camera") => {
    const r = room.current;
    if (!r) return;
    const next = kind === "mic" ? !micOn : !camOn;
    deliberate.current[kind === "mic" ? "mic_lost" : "camera_lost"] = !next;
    if (kind === "mic") {
      setMicOn(next);
      void r.localParticipant.setMicrophoneEnabled(next);
    } else {
      setCamOn(next);
      void r.localParticipant.setCameraEnabled(next).then((pub) => {
        const t = pub?.track?.mediaStreamTrack;
        if (self.current) {
          self.current.style.visibility = next ? "visible" : "hidden";
          if (next && t) self.current.srcObject = new MediaStream([t]);
        }
      });
    }
  };

  const strike = parseStrike(attrs.strike);
  const prompt = parsePrompt(attrs.prompt);
  const phase = attrs.phase ?? "";
  const tile = tileFor(attrs.agent_state);
  const elapsed = started ? (now - started) / 1000 : 0;
  const strikeLeft = strike ? Math.max(0, Math.ceil(strike.seconds_left - (now - strikeAt) / 1000)) : 0;
  const copy = strike ? STRIKE_COPY[strike.kind] : null;
  const ctlClass = (kind: StrikeKind, on: boolean) => `ctl ${on ? "on" : "off"}${lost[kind] ? " lost" : ""}`;

  return (
    <div className={`app ${tile}`}>
      <header className="top">
        <div className="left">
          <div className="brand">intervox</div>
          <div className="role">
            <b>{invite?.role_title ?? "Interview"}</b>
            <span>{invite ? `${minutes(invite.duration_s)} interview` : " "}</span>
          </div>
        </div>
        <div className="right">
          <span className="chip">
            <span className="live">LIVE</span>
            <span className="mono">{clock(elapsed)}</span>
          </span>
          <button className="end" onClick={endNow} disabled={endedHere}>End interview</button>
        </div>
      </header>

      <div className="main">
        <section className="stage">
          <div className="tile">
            <span className="statechip">{chipFor(attrs.agent_state, prompt)}</span>
            <div className="persona">
              <div className="mono-av"><span>V</span></div>
              <div className="wave">
                {Array.from({ length: 24 }, (_, i) => <i key={i} style={{ "--i": i } as CSSProperties} />)}
              </div>
            </div>
            <div className="nameplate"><b>Vox</b><span>AI interviewer</span></div>
            <div className="self">
              <video ref={self} autoPlay muted playsInline />
              <span className="you">You</span>
            </div>
          </div>
          <div className="controls">
            <button className={ctlClass("camera_lost", camOn)} onClick={() => toggle("camera")} aria-pressed={camOn}>
              <div className="ic"><svg viewBox="0 0 24 24"><rect x="2.5" y="6" width="13" height="12" rx="2.5" /><path d="M15.5 10.5l6-3.5v10l-6-3.5" /></svg></div>
              <span>{lost.camera_lost ? "Camera lost" : camOn ? "Camera on" : "Camera off"}</span>
            </button>
            <button className={ctlClass("mic_lost", micOn)} onClick={() => toggle("mic")} aria-pressed={micOn}>
              <div className="ic"><svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21" /></svg></div>
              <span>{lost.mic_lost ? "Mic lost" : micOn ? "Mic on" : "Mic off"}</span>
            </button>
            <button className="ctl" onClick={() => say("repeat")}>
              <div className="ic"><svg viewBox="0 0 24 24"><path d="M4 12a8 8 0 1 0 2.4-5.7" /><path d="M4 4v4.5h4.5" /></svg></div>
              <span>Repeat question</span>
            </button>
          </div>
        </section>

        <aside className="side">
          <div className="qcard">
            <div className="qhead">
              <span>{prompt?.kind === "probe" ? "Follow-up" : "Current question"}</span>
              {invite && <span className="mono">{clock(invite.duration_s - elapsed)} left</span>}
            </div>
            <div className="qtext">{prompt?.text ?? "Vox will ask the first question in a moment."}</div>
          </div>
        </aside>
      </div>

      {!agentHere && !endedHere && dropped === null && !ENDED.has(phase) && !error && (
        <div className="overlay">
          <div className="sheet">
            <div role="progressbar" aria-label="Waiting for Vox" style={{ color: "var(--forest)", marginBottom: 14 }}>
              <Icon name="loader" size={28} />
            </div>
            <h2>{started ? "Vox disconnected" : "Vox is joining…"}</h2>
            <p>
              {started
                ? "Your interviewer dropped from the call. Waiting for them to rejoin. Your answers are saved."
                : "The interview starts when your interviewer joins. Keep this tab open. This usually takes a few seconds."}
            </p>
          </div>
        </div>
      )}
      {strike && copy && !ENDED.has(phase) && (
        <div className="overlay" role="alertdialog">
          <div className="sheet">
            <div className="count">{strikeLeft}<small>seconds</small></div>
            <h2>{copy.title}</h2>
            <p>{copy.body}</p>
            <div className="bar10"><i style={{ width: `${(strikeLeft / STRIKE_WINDOW_S) * 100}%` }} /></div>
            <div className="chances">
              {Array.from({ length: MAX_STRIKES }, (_, i) => <b key={i} className={i < strike.chance ? "used" : ""} />)}
              <span>Chance {strike.chance} of {MAX_STRIKES}</span>
            </div>
          </div>
        </div>
      )}
      {dropped !== null && !endedHere && !ENDED.has(phase) && (
        <div className="overlay">
          <div className="sheet">
            <div className="count">{clock(REJOIN_S - (now - dropped) / 1000)}<small>to rejoin</small></div>
            <h2>Reconnecting…</h2>
            <p>Your connection dropped. This isn&apos;t a strike. Your answers are saved, and Vox will pick up from this question.</p>
          </div>
        </div>
      )}
      {(ENDED.has(phase) || error || endedHere) && (
        <div className="overlay">
          <div className="sheet">
            <h2>{error ? "Connection problem" : phase === "completed" ? "That's the interview. Thank you." : "The interview has ended"}</h2>
            <p>{error || (phase === "completed" ? "Your answers are saved. You can close this tab now." : "The interview stopped early. The recruiter will be in touch.")}</p>
          </div>
        </div>
      )}
    </div>
  );
}
