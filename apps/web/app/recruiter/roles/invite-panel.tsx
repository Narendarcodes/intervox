"use client";

import { useRef, useState } from "react";

import { call } from "@/lib/api";
import { Icon } from "@/lib/icons";
import { parseCandidates, type Candidate } from "@/lib/csv";

type Created = { candidate_name: string; candidate_email: string | null; url: string; expires_at: string };
type Result = { invites: Created[]; failed: { candidate_email: string | null; reason: string }[]; expires_at: string };

/**
 * Invite candidates to one role: type rows, paste a list, or drop a CSV.
 * The links are returned here; this app sends no email, so the recruiter copies them.
 */
export function InvitePanel({ roleId }: { roleId: string; onClose?: () => void }) {
  const [rows, setRows] = useState<Candidate[]>([{ candidate_name: "", candidate_email: "" }]);
  const [result, setResult] = useState<Result | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);
  const [copied, setCopied] = useState(false);
  const file = useRef<HTMLInputElement>(null);

  const set = (i: number, patch: Partial<Candidate>) =>
    setRows((r) => r.map((row, j) => (j === i ? { ...row, ...patch } : row)));

  async function readFile(f: File | undefined) {
    if (!f) return;
    if (f.size > 2 * 1024 * 1024) return setError("That file is over 2 MB.");
    const { candidates, skipped } = parseCandidates(await f.text());
    if (candidates.length === 0) return setError("No candidates found in that file.");
    setRows(candidates);
    setError(skipped ? `${skipped} empty row${skipped === 1 ? "" : "s"} skipped.` : "");
  }

  async function send() {
    const payload = rows.filter((r) => r.candidate_name.trim() || r.candidate_email.trim());
    if (payload.length === 0) return setError("Add at least one candidate.");
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const r = await call<Result>(`/roles/${roleId}/invites/bulk`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ candidates: payload }),
      });
      setResult(r);
      setRows([{ candidate_name: "", candidate_email: "" }]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  const links = result ? result.invites.map((i) => i.url).join("\n") : "";

  return (
    <div>
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          void readFile(e.dataTransfer.files?.[0]);
        }}
        style={{
          border: `1px ${dragging ? "solid" : "dashed"} ${dragging ? "var(--forest)" : "var(--line)"}`,
          background: dragging ? "var(--mint-2)" : "transparent",
          borderRadius: "var(--r-md)",
          padding: 16,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: 16,
          marginBottom: 16,
        }}
      >
        <div>
          <div style={{ fontWeight: 500 }}>Drop a CSV, or choose a file</div>
          <div className="meta" style={{ marginTop: 2 }}>Two columns: name and email. A header row is optional.</div>
        </div>
        <button className="btn sm ghost" style={{ flex: "none" }} onClick={() => file.current?.click()}>
          <Icon name="upload" size={16} />
          Choose file
        </button>
        <input
          ref={file}
          type="file"
          accept=".csv,text/csv"
          hidden
          onChange={(e) => void readFile(e.target.files?.[0])}
        />
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        {rows.map((r, i) => (
          <div key={i} style={{ display: "grid", gridTemplateColumns: "1fr 1fr 40px", gap: 8 }}>
            <input
              className="input"
              aria-label={`Candidate ${i + 1} name`}
              placeholder="Name"
              value={r.candidate_name}
              onChange={(e) => set(i, { candidate_name: e.target.value })}
            />
            <input
              className="input"
              aria-label={`Candidate ${i + 1} email`}
              placeholder="Email"
              type="email"
              value={r.candidate_email}
              onChange={(e) => set(i, { candidate_email: e.target.value })}
            />
            {rows.length > 1 && (
              <button
                className="btn ghost sm"
                aria-label={`Remove candidate ${i + 1}`}
                onClick={() => setRows((rs) => rs.filter((_, j) => j !== i))}
              >
                <Icon name="trash" size={16} />
              </button>
            )}
          </div>
        ))}
      </div>

      <div style={{ display: "flex", gap: 10, marginTop: 14 }}>
        <button className="btn ghost sm" onClick={() => setRows((r) => [...r, { candidate_name: "", candidate_email: "" }])}>
          <Icon name="plus" size={16} />
          Add another
        </button>
        <button className="btn sm" disabled={busy} onClick={send}>
          {busy ? "Creating links…" : `Create ${rows.filter((r) => r.candidate_name.trim() || r.candidate_email.trim()).length || ""} link${rows.length === 1 ? "" : "s"}`}
        </button>
      </div>

      {error && <div className="note alert" style={{ marginTop: 14 }}>{error}</div>}

      {result && (
        <div style={{ marginTop: 18 }}>
          <div className="note mint" style={{ marginBottom: 12 }}>
            <Icon name="check" size={16} />
            <span>
              {result.invites.length} link{result.invites.length === 1 ? "" : "s"} created. Each works once and stops
              working when that interview is completed or after {new Date(result.expires_at).toLocaleDateString()}.
            </span>
          </div>
          {result.invites.map((i) => (
            <div key={i.url} style={{ display: "flex", gap: 10, alignItems: "center", padding: "8px 0", borderTop: "1px solid var(--line)" }}>
              <div style={{ flex: 1, minWidth: 0 }}>
                <b style={{ fontWeight: 500 }}>{i.candidate_name}</b>
                {i.candidate_email && <span className="meta"> · {i.candidate_email}</span>}
                <input
                  readOnly
                  aria-label={`Invite link for ${i.candidate_name}`}
                  className="mono"
                  value={i.url}
                  onFocus={(e) => e.target.select()}
                  style={{ display: "block", width: "100%", marginTop: 4, fontSize: 12, border: 0, background: "transparent", color: "var(--ink-2)" }}
                />
              </div>
              <button
                className="btn sm ghost"
                style={{ flex: "none" }}
                onClick={() => void navigator.clipboard.writeText(i.url).then(() => setCopied(true))}
              >
                <Icon name="copy" size={14} />
                Copy
              </button>
            </div>
          ))}
          {result.invites.length > 1 && (
            <button className="btn ghost sm" style={{ marginTop: 10 }} onClick={() => void navigator.clipboard.writeText(links)}>
              <Icon name="copy" size={14} />
              {copied ? "Copied all" : "Copy all links"}
            </button>
          )}
          {result.failed.length > 0 && (
            <div className="note alert" style={{ marginTop: 12 }}>
              <span>
                {result.failed.length} not created: {result.failed.map((f) => f.reason).join(" ")}
              </span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
