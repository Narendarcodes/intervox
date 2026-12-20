"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { ApiError } from "@/lib/api";
import { Icon } from "@/lib/icons";
import { initials, listInterviews, status, when, type Row } from "@/lib/recruiter";

const TABS = [
  ["all", "All"],
  ["review", "Ready to review"],
  ["decided", "Decided"],
  ["progress", "In progress"],
  ["closed", "Closed"],
] as const;

export default function Interviews() {
  const router = useRouter();
  const [rows, setRows] = useState<Row[] | null>(null);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("all");
  const [q, setQ] = useState("");

  useEffect(() => {
    listInterviews()
      .then((r) => setRows(r.interviews))
      .catch((e) => (e instanceof ApiError && e.status === 401 ? router.replace("/recruiter/sign-in") : setError(e.message)));
  }, [router]);

  const count = (t: string) => (rows ?? []).filter((r) => t === "all" || status(r).tab === t).length;
  const needle = q.trim().toLowerCase();
  const shown = (rows ?? []).filter(
    (r) =>
      (tab === "all" || status(r).tab === tab) &&
      (!needle || `${r.candidate_name} ${r.candidate_email ?? ""}`.toLowerCase().includes(needle)),
  );

  return (
    <>
      <div className="head">
        <div style={{ minWidth: 0 }}>
          <h1>Interviews</h1>
          <p className="sub">Every candidate you&apos;ve invited, newest first.</p>
        </div>
        <Link className="btn" href="/recruiter/roles/new" style={{ flex: "none" }}>
          <Icon name="plus" />
          New role
        </Link>
      </div>
      {error && <div className="note alert">{error}</div>}
      {rows && rows.length === 0 && (
        <div className="panel">
          <h3>No interviews yet</h3>
          <p className="sub">Create a role, then send a candidate their invite link.</p>
        </div>
      )}
      {(!rows || rows.length > 0) && (
        <>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 18, gap: 16 }}>
            <div className="seg">
              {TABS.map(([t, label]) => (
                <button key={t} type="button" className={tab === t ? "on" : ""} onClick={() => setTab(t)}>
                  {label} <span className="n">{rows ? count(t) : ""}</span>
                </button>
              ))}
            </div>
            <div className="search">
              <Icon name="search" />
              <input className="input" placeholder="Search candidates" value={q} onChange={(e) => setQ(e.target.value)} />
            </div>
          </div>
          <table className="t">
            <thead>
              <tr>
                <th>Candidate</th><th>Role</th><th>Status</th><th className="num">Weighted score</th><th className="num">Date</th><th />
              </tr>
            </thead>
            <tbody>
              {shown.map((r) => {
                const s = status(r);
                return (
                  <tr key={r.id} style={{ cursor: "pointer" }} onClick={() => router.push(`/recruiter/interviews/${r.id}`)}>
                    <td>
                      <div className="who">
                        <span className="av">{initials(r.candidate_name)}</span>
                        <div><b>{r.candidate_name}</b><span>{r.candidate_email}</span></div>
                      </div>
                    </td>
                    <td>{r.role_title}</td>
                    <td><span className={`chip ${s.tone}`}>{s.label}</span></td>
                    <td className="num">
                      {r.weighted_score == null ? <span className="meta">—</span> : (
                        <>
                          <span className="mono" style={{ fontSize: 15, fontWeight: 500 }}>{r.weighted_score.toFixed(1)}</span>
                          <span className="meta mono" style={{ marginLeft: 6 }}>{r.assessed_count} of {r.criteria_count}</span>
                        </>
                      )}
                    </td>
                    <td className="num meta mono" style={{ fontSize: 13 }}>{when(r)}</td>
                    <td className="num" style={{ width: 40, color: "var(--ink-3)" }}><Icon name="chevron" size={16} /></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <p className="meta" style={{ marginTop: 18 }}>
            Weighted score is out of 4, over the criteria that were assessed. Intervox never makes the hiring call.
          </p>
        </>
      )}
    </>
  );
}
