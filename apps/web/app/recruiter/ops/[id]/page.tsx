"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useEffect, useState } from "react";

import { ApiError, call } from "@/lib/api";
import { Icon } from "@/lib/icons";
import { getMetrics, type OpsMetrics } from "@/lib/recruiter";
import { endText, type Detail } from "@/lib/scorecard";

const fmt = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const ms = (x: number | null) => (x == null ? "—" : `${x} ms`);
const pct = (x: number | null) => (x == null ? "—" : `${Math.round(x * 100)}%`);
const num = (x: number | null) => (x == null ? "—" : String(x));

export default function Ops({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const [d, setD] = useState<Detail | null>(null);
  const [m, setM] = useState<OpsMetrics | null>(null);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");

  useEffect(() => {
    const redirect = (e: unknown) =>
      e instanceof ApiError && e.status === 401 ? router.replace("/recruiter/sign-in") : setError((e as Error).message);
    call<Detail>(`/interviews/${id}`).then(setD).catch(redirect);
    getMetrics(id)
      .then(setM)
      .catch((e) => (e instanceof ApiError && e.status === 404 ? setNote("No metrics for this interview yet.") : redirect(e)));
  }, [id, router]);

  if (error) return <div className="note alert">{error}</div>;
  if (!d) return <div className="sk" style={{ width: 240, height: 34 }} />;
  const iv = d.interview;

  return (
    <>
      <div className="crumb">
        <Link href="/recruiter">Interviews</Link>
        <Icon name="chevron" size={14} />
        <Link href={`/recruiter/interviews/${id}`}>{iv.candidate_name}</Link>
        <Icon name="chevron" size={14} />
        <span>How the conversation ran</span>
      </div>
      <div className="head">
        <div>
          <h1>How the conversation ran</h1>
          <p className="sub">
            {[iv.role_title, iv.candidate_name, iv.started_at && fmt.format(new Date(iv.started_at)),
              endText(iv.end_reason, iv.status)].filter(Boolean).join(" · ")}
          </p>
        </div>
      </div>

      {note && <div className="note" style={{ marginBottom: 18 }}>{note}</div>}

      {m && (
        <>
          <h2 style={{ marginBottom: 12 }}>Response speed</h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12, marginBottom: 24 }}>
            {([
              ["Typical wait", m.e2e_p50_ms],
              ["Slowest tenth of replies", m.e2e_p95_ms],
            ] as const).map(([label, value]) => (
              <div key={label} className="panel" style={{ padding: 16 }}>
                <div className="meta">{label}</div>
                <div className="mono" style={{ fontSize: 20, marginTop: 4 }}>{ms(value)}</div>
              </div>
            ))}
            <div className="panel" style={{ padding: 16 }}>
              <div className="meta">Replies that took too long</div>
              <div className="mono" style={{ fontSize: 20, marginTop: 4 }}>{num(m.over_budget_turns)}</div>
            </div>
            <div className="panel" style={{ padding: 16 }}>
              <div className="meta">Share the candidate spoke</div>
              <div className="mono" style={{ fontSize: 20, marginTop: 4 }}>{pct(m.talk_ratio)}</div>
            </div>
          </div>

          <h2 style={{ marginBottom: 12 }}>How it went</h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12, marginBottom: 24 }}>
            {([
              ["Questions asked", num(m.questions_asked), `of ${num(m.questions_planned)} planned`],
              ["Follow-ups asked", num(m.probes_total), ""],
              ["Times the candidate spoke over Vox", num(m.interruptions), ""],
              ["Connection drops", num(m.reconnects), "not counted as pauses"],
            ] as const).map(([label, value, hint]) => (
              <div key={label} className="panel" style={{ padding: 16 }}>
                <div className="meta">{label}</div>
                <div className="mono" style={{ fontSize: 20, marginTop: 4 }}>{value}</div>
                {hint && <div className="meta" style={{ marginTop: 2 }}>{hint}</div>}
              </div>
            ))}
          </div>

          <h2 style={{ marginBottom: 12 }}>Pauses and silences</h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12, marginBottom: 24 }}>
            {([
              ["Pauses", num(m.strikes), "the candidate stepped away"],
              ["Long silences", num(m.dead_air_count), ms(m.dead_air_ms) + " in total"],
              ["Candidate answers", m.answer_words_avg == null ? "—" : `${Math.round(m.answer_words_avg)} words`, "on average"],
              ["Time used", pct(m.time_used_ratio), "of the planned interview"],
            ] as const).map(([label, value, hint]) => (
              <div key={label} className="panel" style={{ padding: 16 }}>
                <div className="meta">{label}</div>
                <div className="mono" style={{ fontSize: 20, marginTop: 4 }}>{value}</div>
                {hint && <div className="meta" style={{ marginTop: 2 }}>{hint}</div>}
              </div>
            ))}
          </div>

          <p className="meta">
            Recorded {m.computed_at ? fmt.format(new Date(m.computed_at)) : ""}. These numbers describe how the
            conversation ran. They never change a score.
          </p>
        </>
      )}
    </>
  );
}
