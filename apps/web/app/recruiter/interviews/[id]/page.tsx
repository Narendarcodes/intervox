"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useEffect, useState } from "react";

import { ApiError, call } from "@/lib/api";
import { Icon } from "@/lib/icons";
import { initials } from "@/lib/recruiter";
import { clock, endText, eventText, isStrike, latency, type Detail } from "@/lib/scorecard";

const fmt = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const ms = (x: number | null) => (x == null ? "—" : `${x} ms`);

export default function Scorecard({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const [d, setD] = useState<Detail | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    call<Detail>(`/interviews/${id}`)
      .then(setD)
      .catch((e) => (e instanceof ApiError && e.status === 401 ? router.replace("/recruiter/sign-in") : setError(e.message)));
  }, [id, router]);

  if (error) return <div className="note alert">{error}</div>;
  if (!d) return <div className="sk" style={{ width: 240, height: 34 }} />;
  const iv = d.interview;
  const first = iv.candidate_name.split(/\s+/)[0];
  const lat = latency(d.turns);
  const t0 = iv.started_at ? Date.parse(iv.started_at) : null;
  const scored = d.evaluation?.weighted_score != null;

  return (
    <>
      <div className="crumb">
        <Link href="/recruiter">Interviews</Link>
        <Icon name="chevron" size={14} />
        <span>{iv.candidate_name}</span>
      </div>
      <div className="head" style={{ alignItems: "center" }}>
        <div style={{ display: "flex", gap: 16, alignItems: "center" }}>
          <span className="av" style={{ width: 56, height: 56, fontSize: 18 }}>{initials(iv.candidate_name)}</span>
          <div>
            <h1>{iv.candidate_name}</h1>
            <p className="sub">
              {[iv.role_title, iv.started_at && fmt.format(new Date(iv.started_at)), iv.duration_s != null && clock(iv.duration_s), endText(iv.end_reason, iv.status)]
                .filter(Boolean)
                .join(" · ")}
            </p>
          </div>
        </div>
        {scored ? (
          <span className="chip cur mono">{d.evaluation!.weighted_score!.toFixed(1)} · {d.evaluation!.assessed_count} of {iv.criteria.length} assessed</span>
        ) : (
          <span className="chip">Not scored yet</span>
        )}
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 400px", gap: 28, alignItems: "start" }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
          <section className="card" style={{ padding: 20 }}>
            <h2 style={{ marginBottom: 12 }}>Criteria</h2>
            {iv.criteria.map((c) => (
              <div key={c.id} style={{ display: "flex", justifyContent: "space-between", padding: "10px 0", borderTop: "1px solid var(--line)" }}>
                <span>{c.name}</span>
                <span className="meta">Not scored yet</span>
              </div>
            ))}
          </section>
          <section className="card" style={{ padding: 20 }}>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 12 }}>
              <h3>Response time</h3>
              <span className="meta">From the candidate finishing to Vox speaking. {lat.measured} turns measured.</span>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12 }}>
              {([["Median", lat.p50], ["95th percentile", lat.p95], ["Slowest", lat.max]] as const).map(([k, v]) => (
                <div key={k} className="panel" style={{ padding: 14 }}>
                  <div className="meta">{k}</div>
                  <div className="mono" style={{ fontSize: 20, marginTop: 4 }}>{ms(v)}</div>
                </div>
              ))}
            </div>
          </section>
          <section className="card" style={{ padding: 20 }}>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 12 }}>
              <h3>Integrity</h3>
              <span className="meta">{d.strikes} {d.strikes === 1 ? "pause" : "pauses"}. Listed separately. Never changes a score.</span>
            </div>
            {d.session_events.length === 0 && <p className="meta">Nothing to report.</p>}
            {d.session_events.map((e, i) => (
              <div key={i} style={{ display: "flex", gap: 12, alignItems: "center", padding: "6px 0", color: isStrike(e.kind) ? "var(--alert)" : undefined }}>
                <span className="mono" style={{ width: 48 }}>{t0 ? clock(Math.max(0, (Date.parse(e.at) - t0) / 1000)) : ""}</span>
                <span>{eventText(e.kind)}</span>
              </div>
            ))}
          </section>
        </div>
        <section className="card" style={{ padding: 20 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <h3>Transcript</h3>
            <span className="chip line"><Icon name="lock" size={14} />Only you can see this</span>
          </div>
          {d.turns.length === 0 && <p className="meta">No transcript yet.</p>}
          {d.turns.map((t) => (
            <div key={t.seq} style={{ display: "flex", gap: 14, padding: "10px 12px", borderRadius: 12, background: t.speaker === "candidate" ? "var(--mint-2)" : undefined, marginTop: 4 }}>
              <span className="meta mono" style={{ width: 18 }}>{t.seq}</span>
              <div>
                <b style={{ fontWeight: 600 }}>{t.speaker === "agent" ? "Vox" : first}</b>
                <p style={{ marginTop: 4, lineHeight: "20px" }}>{t.text}{t.interrupted && <span className="meta"> (cut off)</span>}</p>
              </div>
            </div>
          ))}
        </section>
      </div>
    </>
  );
}
