"use client";

import { useRouter } from "next/navigation";
import { use, useCallback, useEffect, useRef, useState } from "react";

import { getInvite, join, minutes, type Invite } from "@/lib/api";
import { enterFullscreen } from "@/lib/live";
import { barsFor, rmsDb, smooth } from "@/lib/meter";
import { Icon } from "@/lib/icons";

type Phase = "checking" | "ready" | "blocked";
const BARS = 12;

/** Both tracks must exist and be live (AC-6.5). */
function tracksLive(stream: MediaStream | null): boolean {
  const v = stream?.getVideoTracks()[0];
  const a = stream?.getAudioTracks()[0];
  return v?.readyState === "live" && a?.readyState === "live";
}

export default function CheckPage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = use(params);
  const router = useRouter();
  const [invite, setInvite] = useState<Invite | null>(null);
  const [phase, setPhase] = useState<Phase>("checking");
  const [blocked, setBlocked] = useState({ camera: false, mic: false });
  const [names, setNames] = useState({ camera: "", mic: "" });
  const [level, setLevel] = useState(0);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState("");
  const stream = useRef<MediaStream | null>(null);
  const video = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    getInvite(token).then(setInvite).catch(() => router.replace(`/i/${token}`));
  }, [token, router]);

  const start = useCallback(async () => {
    setPhase("checking");
    stream.current?.getTracks().forEach((t) => t.stop());
    const get = (c: MediaStreamConstraints) => navigator.mediaDevices.getUserMedia(c);
    const [cam, mic] = await Promise.allSettled([get({ video: true }), get({ audio: true })]);
    setBlocked({ camera: cam.status === "rejected", mic: mic.status === "rejected" });
    if (cam.status === "rejected" || mic.status === "rejected") {
      [cam, mic].forEach((r) => r.status === "fulfilled" && r.value.getTracks().forEach((t) => t.stop()));
      return setPhase("blocked");
    }
    const s = new MediaStream([...cam.value.getTracks(), ...mic.value.getTracks()]);
    stream.current = s;
    setNames({ camera: s.getVideoTracks()[0].label, mic: s.getAudioTracks()[0].label });
    if (video.current) video.current.srcObject = s;
    const recheck = () => setPhase(tracksLive(s) ? "ready" : "blocked");
    s.getTracks().forEach((t) => t.addEventListener("ended", recheck));
    recheck();
  }, []);

  useEffect(() => {
    start();
    return () => stream.current?.getTracks().forEach((t) => t.stop());
  }, [start]);

  // Mic level as bars only (no raw numbers on screen). The AudioContext can start
  // suspended under the autoplay policy, so resume it now and on the next tap.
  useEffect(() => {
    if (phase !== "ready" || !stream.current) return;
    const ctx = new AudioContext();
    const resume = () => void ctx.resume();
    resume();
    window.addEventListener("pointerdown", resume);
    const an = ctx.createAnalyser();
    an.fftSize = 1024;
    ctx.createMediaStreamSource(stream.current).connect(an);
    const buf = new Float32Array(an.fftSize);
    let raf = 0;
    let shown = 0;
    let smoothed = 0;
    let last = performance.now();
    const tick = (now: number) => {
      an.getFloatTimeDomainData(buf);
      smoothed = smooth(smoothed, barsFor(rmsDb(buf), BARS), now - last);
      last = now;
      const n = Math.round(smoothed);
      if (n !== shown) setLevel((shown = n));
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("pointerdown", resume);
      void ctx.close();
    };
  }, [phase]);

  async function begin() {
    setStarting(true);
    setError("");
    // Fullscreen must be requested inside this click; the client-side navigation to the
    // live page keeps it. Consent was already taken on the invite page before this.
    enterFullscreen();
    try {
      const j = await join(token);
      sessionStorage.setItem(`iv:${token}`, JSON.stringify(j));
      router.push(`/i/${token}/live`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
      setStarting(false);
    }
  }

  const which = blocked.camera && blocked.mic ? "Camera and microphone are" : blocked.camera ? "Camera is" : "Microphone is";
  return (
    <>
      <header className="top">
        <div className="left">
          <div className="brand">intervox</div>
          {invite && (
            <div className="role"><b>{invite.role_title}</b><span>{minutes(invite.duration_s)}</span></div>
          )}
        </div>
        <div className="step">Consent · <b>Device check</b> · Interview</div>
      </header>
      <main style={{ display: "grid", gridTemplateColumns: "1fr 380px", gap: 20, padding: "0 28px 28px" }}>
        <section>
          <div className="stagec" style={{ display: phase === "ready" ? "block" : "none" }}>
            <video ref={video} autoPlay muted playsInline />
            <span style={{ position: "absolute", left: 20, top: 20, height: 30, padding: "0 12px", borderRadius: 999, background: "rgba(0,0,0,.4)", color: "#fff", fontSize: 13, display: "flex", alignItems: "center" }}>You</span>
          </div>
          {phase === "checking" && (
            <div className="stagec" style={{ background: "var(--forest)", display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", flexDirection: "column", gap: 12 }}>
              <Icon name="loader" size={28} />
              <div style={{ fontSize: 15 }}>Allow camera and microphone access</div>
              <div style={{ fontSize: 13, color: "rgba(255,255,255,.65)" }}>Your browser will ask. Choose Allow.</div>
            </div>
          )}
          {phase === "blocked" && (
            <div className="stagec" style={{ background: "var(--card)", border: "1px solid var(--line)", display: "flex", alignItems: "center", justifyContent: "center" }}>
              <div style={{ maxWidth: 440, textAlign: "center" }}>
                <span style={{ width: 52, height: 52, borderRadius: "50%", background: "var(--alert-bg)", color: "var(--alert)", display: "inline-flex", alignItems: "center", justifyContent: "center" }}>
                  <Icon name={blocked.camera ? "videoOff" : "mic"} size={22} />
                </span>
                <h2 style={{ marginTop: 14 }}>{which} blocked</h2>
                <p className="body" style={{ marginTop: 6 }}>Allow access for this site, then try again.</p>
              </div>
            </div>
          )}
        </section>
        <aside style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <div className="card" style={{ padding: 22 }}>
            <h2>Check your camera and mic</h2>
            <p className="body" style={{ marginTop: 6 }}>You need both to start the interview.</p>
            <div style={{ display: "flex", flexDirection: "column", gap: 14, marginTop: 20 }}>
              <Device label="Camera" name={names.camera} blocked={blocked.camera} />
              <Device label="Microphone" name={names.mic} blocked={blocked.mic} />
              <div>
                <div className="meta">Mic level</div>
                <div className="lvl" style={{ marginTop: 8 }}>
                  {Array.from({ length: BARS }, (_, i) => (
                    <i key={i} className={i < level ? "on" : ""} style={{ height: Math.min(28, 8 + i * 4) }} />
                  ))}
                </div>
                <div className="meta" style={{ marginTop: 8 }}>Say a few words. The bars should move.</div>
              </div>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 8, marginTop: 20, fontSize: 14 }}>
              {phase === "checking" && <div className="meta" style={{ fontSize: 13 }}>Checking your camera and microphone…</div>}
              {phase !== "checking" && (
                <>
                  <Status ok={!blocked.camera} what="Camera" />
                  <Status ok={!blocked.mic} what="Microphone" />
                </>
              )}
            </div>
            {error && <div className="note alert" style={{ marginTop: 16 }}>{error}</div>}
            <button className="btn" style={{ marginTop: 20 }} disabled={phase !== "ready" || starting} onClick={begin}>
              {starting ? "Starting…" : "Start interview"}
            </button>
            {phase === "blocked" && (
              <button className="btn ghost" style={{ marginTop: 10 }} onClick={start}>Try again</button>
            )}
          </div>
          {phase === "blocked" ? (
            <div className="card" style={{ padding: 20 }}>
              <div style={{ fontSize: 14, fontWeight: 600, marginBottom: 10 }}>How to allow it</div>
              <div style={{ display: "flex", flexDirection: "column", gap: 10, fontSize: 13.5, lineHeight: "19px", color: "var(--ink-2)" }}>
                <div><b style={{ color: "var(--ink)", fontWeight: 500 }}>Chrome, Edge:</b> click the camera icon in the address bar and choose Always allow.</div>
                <div><b style={{ color: "var(--ink)", fontWeight: 500 }}>Safari:</b> open Safari, then Settings for this website, and set Camera and Microphone to Allow.</div>
                <div><b style={{ color: "var(--ink)", fontWeight: 500 }}>Firefox:</b> click the camera icon in the address bar and remove the block.</div>
              </div>
            </div>
          ) : (
            <div className="card" style={{ padding: 20 }}>
              <div style={{ display: "flex", gap: 10, fontSize: 14, color: "var(--ink-2)" }}>
                <Icon name="headphones" />Tip: wear headphones so Vox doesn&apos;t hear itself.
              </div>
            </div>
          )}
        </aside>
      </main>
    </>
  );
}

function Device({ label, name, blocked }: { label: string; name: string; blocked: boolean }) {
  return (
    <div>
      <div className="meta" style={{ marginBottom: 6 }}>{label}</div>
      <div className="field">
        {blocked ? <span style={{ color: "var(--alert)" }}>Blocked</span> : <span>{name || "Waiting for access"}</span>}
      </div>
    </div>
  );
}

function Status({ ok, what }: { ok: boolean; what: string }) {
  return (
    <div style={{ display: "flex", gap: 8, color: ok ? "var(--ink)" : "var(--alert)" }}>
      <Icon name={ok ? "check" : "x"} /> {what} is {ok ? "working" : "blocked"}
    </div>
  );
}
