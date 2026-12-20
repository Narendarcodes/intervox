"use client";

import { useRouter } from "next/navigation";
import { use, useEffect, useRef, useState } from "react";

import { ApiError, consent, getInvite, minutes, type Invite } from "@/lib/api";
import { Icon } from "@/lib/icons";

const RULES = [
  { icon: "monitor", head: "Stay on this tab.", text: "Switching to another tab or app pauses the interview." },
  { icon: "mic", head: "Keep your microphone on.", text: "If it stops unexpectedly, the interview pauses." },
  { icon: "video", head: "Keep your camera on.", text: "If it stops unexpectedly, the interview pauses." },
] as const;

export default function InvitePage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = use(params);
  const router = useRouter();
  const [invite, setInvite] = useState<Invite | null>(null);
  const [gone, setGone] = useState(false);
  const [agreed, setAgreed] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const picker = useRef<HTMLInputElement>(null);

  useEffect(() => {
    getInvite(token)
      .then((i) => (i.consented ? router.replace(`/i/${token}/check`) : setInvite(i)))
      .catch(() => setGone(true));
  }, [token, router]);

  function pick(f: File | undefined) {
    setError("");
    if (!f) return;
    if (f.type !== "application/pdf") return setError("Please choose a PDF.");
    if (f.size > 5 * 1024 * 1024) return setError("Your resume must be 5 MB or smaller.");
    setFile(f);
  }

  async function submit() {
    setBusy(true);
    setError("");
    try {
      await consent(token, file);
      router.push(`/i/${token}/check`);
    } catch (e) {
      if (e instanceof ApiError && e.status === 410) setGone(true);
      setError(e instanceof Error ? e.message : "Something went wrong.");
      setBusy(false);
    }
  }

  if (gone) {
    return (
      <Shell>
        <div className="card" style={{ width: 560, padding: 36, textAlign: "center", marginTop: 60 }}>
          <span style={{ width: 52, height: 52, borderRadius: "50%", background: "var(--canvas)", display: "inline-flex", alignItems: "center", justifyContent: "center", color: "var(--ink-2)" }}>
            <Icon name="unlink" size={22} />
          </span>
          <h1 style={{ marginTop: 18, fontSize: 28, lineHeight: "34px" }}>This link has expired</h1>
          <p className="body" style={{ marginTop: 10 }}>
            It may have already been used. Ask the recruiter who invited you to send a new one.
          </p>
        </div>
      </Shell>
    );
  }
  if (!invite) return <Shell />;

  return (
    <Shell step>
      <div className="card" style={{ width: 560, padding: 32 }}>
        <h1>{invite.role_title}</h1>
        <p className="body" style={{ marginTop: 10 }}>
          A {minutes(invite.duration_s).replace(" min", "-minute")} video interview with Vox, our AI
          interviewer. Just talk it through as you would on a call. You can ask Vox to repeat a
          question anytime.
        </p>
        <div className="note mint" style={{ marginTop: 20, display: "flex", gap: 10 }}>
          <Icon name="file" />
          <span>
            We never record your video or voice, only a written transcript of your answers. A
            recruiter reads it and makes the decision.
          </span>
        </div>
        <h2 style={{ fontSize: 17, lineHeight: "24px", margin: "26px 0 14px" }}>Before you start</h2>
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          {RULES.map((r) => (
            <div className="rule" key={r.head}>
              <span className="ic"><Icon name={r.icon} /></span>
              <span>
                <b style={{ fontWeight: 500 }}>{r.head}</b>
                <br />
                <span style={{ color: "var(--ink-2)" }}>{r.text}</span>
              </span>
            </div>
          ))}
        </div>
        <p className="meta" style={{ fontSize: 13, lineHeight: "19px", marginTop: 14 }}>
          If your tab, camera or microphone drops, you have 10 seconds to fix it. Fix it in
          time and Vox repeats the question. Miss the window and the interview ends. Three
          drops end it either way. If your internet drops, that doesn&apos;t count, and you can
          rejoin within 10 minutes.
        </p>
        <div className="hr" style={{ margin: "24px 0" }} />
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, border: `1px ${file ? "solid" : "dashed"} var(--line)`, borderRadius: "var(--r-md)", padding: "14px 16px" }}>
          <div>
            <div style={{ fontSize: 14, fontWeight: 500 }}>
              {file ? file.name : <>Resume <span className="meta">optional</span></>}
            </div>
            <div className="meta" style={{ marginTop: 2 }}>
              {busy && file ? "Uploading your resume…" : "PDF up to 5 MB. Vox may ask you about your experience."}
            </div>
          </div>
          <button className="btn ghost" style={{ width: "auto", height: 40, padding: "0 14px", fontSize: 14 }} onClick={() => picker.current?.click()} disabled={busy}>
            <Icon name="upload" />
            {file ? "Replace" : "Upload"}
          </button>
          <input ref={picker} type="file" accept="application/pdf" hidden data-testid="resume" onChange={(e) => pick(e.target.files?.[0])} />
        </div>
        {error && <div className="note alert" style={{ marginTop: 16 }}>{error}</div>}
        <label style={{ display: "flex", gap: 12, marginTop: 20, fontSize: 14, lineHeight: "20px", cursor: "pointer" }}>
          <input type="checkbox" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} hidden />
          <span className={`check${agreed ? " on" : ""}`}>{agreed && <Icon name="check" size={14} />}</span>
          I agree to an interview with an AI interviewer, to my answers being transcribed and
          reviewed, and to the rules above.
        </label>
        <button className="btn" style={{ marginTop: 20 }} disabled={!agreed || busy} onClick={submit}>
          {busy ? (file ? "Uploading…" : "Saving…") : "Continue"}
        </button>
      </div>
    </Shell>
  );
}

function Shell({ step, children }: { step?: boolean; children?: React.ReactNode }) {
  return (
    <>
      <header className="top">
        <div className="brand">intervox</div>
        {step && (
          <div className="step"><b>Consent</b> · Device check · Interview</div>
        )}
      </header>
      <main className="wrap">{children}</main>
    </>
  );
}
