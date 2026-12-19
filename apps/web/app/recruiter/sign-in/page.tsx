"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { signIn } from "@/lib/recruiter";

export default function SignIn() {
  const router = useRouter();
  const [passcode, setPasscode] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await signIn(passcode);
      router.replace("/recruiter");
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  }

  return (
    <main style={{ minHeight: "100vh", display: "grid", placeItems: "center", padding: 24 }}>
      <form className="card" onSubmit={submit} style={{ width: 380, padding: 32, display: "flex", flexDirection: "column", gap: 18 }}>
        <div className="brand" style={{ padding: 0 }}>intervox</div>
        <div>
          <h2>Recruiter sign-in</h2>
          <p className="sub">Enter your team passcode.</p>
        </div>
        <div className="field">
          <label htmlFor="passcode">Passcode</label>
          <input id="passcode" className="input" type="password" autoComplete="current-password" autoFocus
            value={passcode} onChange={(e) => setPasscode(e.target.value)} />
        </div>
        {error && <div className="note alert" role="alert">{error}</div>}
        <button className="btn" disabled={busy || !passcode}>Sign in</button>
      </form>
    </main>
  );
}
