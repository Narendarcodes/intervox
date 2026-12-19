"use client";

import "../../../live.css";

import { Room, RoomEvent, Track, type Participant, type RemoteTrack } from "livekit-client";
import { useRouter } from "next/navigation";
import { use, useEffect, useRef, useState, type CSSProperties } from "react";

import { getInvite, minutes, type Invite, type Join } from "@/lib/api";
import {
  chipFor,
  clock,
  control,
  ENDED,
  isInterviewerCaption,
  MAX_STRIKES,
  parsePrompt,
  parseStrike,
  STRIKE_COPY,
  STRIKE_WINDOW_S,
  tileFor,
} from "@/lib/live";
import { publishIncident, watchStrikes, type StrikeKind } from "@/lib/strikes";

type Line = { id: string; at: number; text: string };
const REJOIN_S = 600;
const isAgent = (p: Participant) => p.isAgent || p.identity.startsWith("agent");

export default function LivePage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = use(params);
  const router = useRouter();
  const [invite, setInvite] = useState<Invite | null>(null);
  const [attrs, setAttrs] = useState<Record<string, string>>({});
  const [lines, setLines] = useState<Line[]>([]);
  const [lost, setLost] = useState<Record<StrikeKind, boolean>>({ tab_hidden: false, mic_lost: false, camera_lost: false });
  const [captions, setCaptions] = useState(true);
  const [dropped, setDropped] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [now, setNow] = useState(() => Date.now());
  const [started] = useState(() => Date.now());
  const [strikeAt, setStrikeAt] = useState(0);
  const room = useRef<Room | null>(null);
  const self = useRef<HTMLVideoElement>(null);
  const feed = useRef<HTMLDivElement>(null);

  useEffect(() => {
    getInvite(token).then(setInvite).catch(() => undefined);
    const id = setInterval(() => setNow(Date.now()), 250);
    return () => clearInterval(id);
  }, [token]);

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
    r.on(RoomEvent.ParticipantAttributesChanged, (_c, p) => agentAttrs(p))
      .on(RoomEvent.ParticipantConnected, agentAttrs)
      .on(RoomEvent.TrackSubscribed, (t: RemoteTrack) => {
        if (t.kind === Track.Kind.Audio) document.body.appendChild(t.attach());
      })
      .on(RoomEvent.TrackUnsubscribed, (t) => t.detach().forEach((el) => el.remove()))
      .on(RoomEvent.Reconnecting, () => setDropped(Date.now()))
      .on(RoomEvent.Reconnected, () => setDropped(null))
      .on(RoomEvent.Disconnected, () => !cancelled && setDropped((d) => d ?? Date.now()));
    r.registerTextStreamHandler("lk.transcription", async (reader, info) => {
      const lp = r.localParticipant;
      const local = { identity: lp.identity, trackSids: [...lp.trackPublications.keys()] };
      const a = reader.info.attributes ?? {};
      if (!isInterviewerCaption(info.identity, a, local)) return;
      const id = a["lk.segment_id"] ?? reader.info.id;
      const at = Date.now();
      for await (const chunk of reader)
        setLines((ls) => {
          const i = ls.findIndex((l) => l.id === id);
          if (i < 0) return [...ls, { id, at, text: chunk }];
          return ls.map((l, k) => (k === i ? { ...l, text: l.text + chunk } : l));
        });
    });
    (async () => {
      try {
        stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: true });
        if (cancelled) return;
        if (self.current) self.current.srcObject = stream;
        await r.connect(j.livekit_url, j.token);
        const [audio] = stream.getAudioTracks();
        const [video] = stream.getVideoTracks();
        await r.localParticipant.publishTrack(audio, { source: Track.Source.Microphone });
        await r.localParticipant.publishTrack(video, { source: Track.Source.Camera });
        const send = publishIncident(r);
        stopStrikes = watchStrikes({ audio, video }, (m) => {
          setLost((l) => ({ ...l, [m.kind]: m.on }));
          send(m);
        });
        r.remoteParticipants.forEach(agentAttrs);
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
  useEffect(() => {
    if (feed.current) feed.current.scrollTop = feed.current.scrollHeight;
  }, [lines]);

  const say = (action: "repeat" | "end") =>
    void room.current?.localParticipant.publishData(control(action), { topic: "control", reliable: true });

  const strike = parseStrike(attrs.strike);
  const prompt = parsePrompt(attrs.prompt);
  const phase = attrs.phase ?? "";
  const tile = tileFor(attrs.agent_state);
  const elapsed = (now - started) / 1000;
  const strikeLeft = strike ? Math.max(0, Math.ceil(strike.seconds_left - (now - strikeAt) / 1000)) : 0;
  const copy = strike ? STRIKE_COPY[strike.kind] : null;
  const mark = (kind: StrikeKind) => (lost[kind] ? "ctl static lost" : "ctl static");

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
          <button className="end" onClick={() => say("end")}>End interview</button>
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
            <div className={mark("camera_lost")}>
              <div className="ic"><svg viewBox="0 0 24 24"><rect x="2.5" y="6" width="13" height="12" rx="2.5" /><path d="M15.5 10.5l6-3.5v10l-6-3.5" /></svg></div>
              <span>{lost.camera_lost ? "Camera lost" : "Camera"}</span>
            </div>
            <div className={mark("mic_lost")}>
              <div className="ic"><svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21" /></svg></div>
              <span>{lost.mic_lost ? "Mic lost" : "Mic"}</span>
            </div>
            <button className={captions ? "ctl on" : "ctl"} onClick={() => setCaptions((c) => !c)}>
              <div className="ic"><svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="3" /><path d="M10 10.2a2.2 2.2 0 1 0 0 3.6M16.5 10.2a2.2 2.2 0 1 0 0 3.6" /></svg></div>
              <span>Captions</span>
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
          <div className={captions ? "panel" : "panel off"}>
            <h3>Captions <span>Vox only</span></h3>
            <div className="feed" ref={feed}>
              {lines.map((l, i) => (
                <div key={l.id} className={i === lines.length - 1 ? "line now" : "line"}>
                  <small>{clock((l.at - started) / 1000)}</small>
                  {i === lines.length - 1 ? <p>{l.text}</p> : l.text}
                </div>
              ))}
            </div>
          </div>
        </aside>
      </div>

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
      {dropped !== null && !ENDED.has(phase) && (
        <div className="overlay">
          <div className="sheet">
            <div className="count">{clock(REJOIN_S - (now - dropped) / 1000)}<small>to rejoin</small></div>
            <h2>Reconnecting…</h2>
            <p>Your connection dropped. This isn&apos;t a strike. Your answers are saved, and Vox will pick up from this question.</p>
          </div>
        </div>
      )}
      {(ENDED.has(phase) || error) && (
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
