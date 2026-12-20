// Recruiter API (iv-8): the session cookie rides along through the /api rewrite.
import { call } from "./api";

export type Row = {
  id: string;
  candidate_name: string;
  candidate_email: string | null;
  role_title: string;
  status: string;
  end_reason: string | null;
  started_at: string | null;
  ended_at: string | null;
  invite_expires_at: string | null;
  criteria_count: number;
  weighted_score: number | null;
  assessed_count: number | null;
  decision: string | null;
};
export type Criterion = { id: string; name: string; description: string; weight: number; anchors: string[] };
export type Question = { id: string; text: string; criteria: string[]; weight: number };
export type RoleIn = { title: string; jd: string; criteria: Criterion[]; questions: Question[]; duration_s: number };
export type Role = RoleIn & { id: string; created_at: string };

const json = (method: string, body: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const signIn = (passcode: string) => call<void>("/auth/session", json("POST", { passcode }));
export const signOut = () => call<void>("/auth/session", { method: "DELETE" });
export const listInterviews = () => call<{ interviews: Row[] }>("/interviews");
export const createRole = (r: RoleIn) => call<{ id: string }>("/roles", json("POST", r));
export const getRole = (id: string) => call<Role>(`/roles/${id}`);
export const updateRole = (id: string, r: RoleIn) => call<Role>(`/roles/${id}`, json("PUT", r));
export const deleteRole = (id: string) => call<void>(`/roles/${id}`, { method: "DELETE" });
export const createInvite = (roleId: string, candidate_name: string, candidate_email: string) =>
  call<{ token: string; url: string; expires_at: string }>(
    `/roles/${roleId}/invites`,
    json("POST", { candidate_name, candidate_email: candidate_email || null }),
  );

/** Status chip: label, chip class, and the list tab it falls under. */
export function status(r: Row): { label: string; tone: string; tab: string } {
  if (r.end_reason === "ended_integrity" || r.status === "ended_integrity")
    return { label: "Ended: integrity", tone: "alert", tab: "closed" };
  if (r.decision) return { label: r.decision[0].toUpperCase() + r.decision.slice(1), tone: r.decision === "advance" ? "brand" : "line", tab: "decided" };
  const s: Record<string, [string, string, string]> = {
    invited: ["Invited", "", "progress"],
    consented: ["Invited", "", "progress"],
    live: ["Live", "line", "progress"],
    paused: ["Paused", "line", "progress"],
    completed: ["Not scored yet", "", "review"],
    evaluated: ["Ready", "cur", "review"],
    failed: ["Failed", "", "closed"],
    abandoned: ["Abandoned", "", "closed"],
  };
  const [label, tone, tab] = s[r.status] ?? [r.status, "", "closed"];
  return { label, tone, tab };
}

const fmt = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });

export function when(r: Row): string {
  if (r.status === "live") return "now";
  const t = r.ended_at ?? r.started_at;
  if (t) return fmt.format(new Date(t));
  return r.invite_expires_at ? `expires ${day.format(new Date(r.invite_expires_at))}` : "";
}

export const initials = (n: string) =>
  n.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("");

export type Decision = "advance" | "hold" | "reject";

export const saveDecision = (id: string, decision: Decision, note: string) =>
  call<{ decision: string; decision_note: string | null; decided_at: string }>(
    `/interviews/${id}/decision`,
    json("POST", { decision, note }),
  );

export const getMetrics = (id: string) => call<OpsMetrics>(`/interviews/${id}/metrics`);

export type OpsMetrics = {
  computed_at: string;
  e2e_p50_ms: number | null;
  e2e_p95_ms: number | null;
  over_budget_turns: number | null;
  talk_ratio: number | null;
  dead_air_count: number | null;
  dead_air_ms: number | null;
  interruptions: number | null;
  reconnects: number | null;
  strikes: number | null;
  questions_planned: number | null;
  questions_asked: number | null;
  probes_total: number | null;
  criteria_covered: string[] | null;
  answer_words_avg: number | null;
  wpm: number | null;
  time_used_ratio: number | null;
};

export type Suggestion = { criteria: Criterion[]; questions: Question[] };

export const suggestRole = (title: string, jd: string) =>
  call<Suggestion>("/roles/suggest", json("POST", { title, jd }));
