// r3 scorecard helpers (iv-8d): pure, so the page stays thin.
import type { CriterionScore } from "./scores";

export type Metrics = { e2e_ms: number | null; stt_ms: number | null; llm_ttft_ms: number | null; tts_ttfb_ms: number | null };
export type Turn = { seq: number; speaker: "agent" | "candidate"; text: string; interrupted: boolean; metrics: Metrics | null };
export type Event = { kind: string; at: string; detail: Record<string, unknown> | null };
export type Detail = {
  interview: {
    id: string; candidate_name: string; status: string; end_reason: string | null; started_at: string | null;
    ended_at: string | null; duration_s: number | null; role_title: string; criteria: { id: string; name: string; weight?: number }[];
  };
  turns: Turn[];
  session_events: Event[];
  strikes: number;
  evaluation: {
    weighted_score: number | null;
    assessed_count: number | null;
    scores: CriterionScore[];
    summary: string | null;
    flags: Record<string, unknown> | null;
    decision: string | null;
    decision_note: string | null;
    decided_at: string | null;
  } | null;
}; // fmt: skip

/** Nearest-rank percentile; null when there is nothing measured. */
export function pct(xs: number[], p: number): number | null {
  if (!xs.length) return null;
  const s = [...xs].sort((a, b) => a - b);
  return s[Math.min(s.length - 1, Math.max(0, Math.ceil((p / 100) * s.length) - 1))];
}

export function latency(turns: Turn[]) {
  const e2e = turns.map((t) => t.metrics?.e2e_ms).filter((x): x is number => x != null);
  return { measured: e2e.length, p50: pct(e2e, 50), p95: pct(e2e, 95), max: e2e.length ? Math.max(...e2e) : null };
}

export const clock = (s: number) =>
  `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

const EVENT: Record<string, string> = {
  strike_tab_hidden: "Left the interview tab. Interview paused.",
  strike_mic_lost: "Microphone turned off. Interview paused.",
  strike_camera_lost: "Camera turned off. Interview paused.",
  strike_fixed: "Back on track. Interview resumed.",
  strike_timeout: "Didn't come back in time. Interview ended.",
  reconnect: "Connection dropped and rejoined. Not a pause.",
  disconnect: "Connection dropped.",
  interrupt: "Spoke over Vox.",
  error: "Something went wrong on our side.",
};
export const eventText = (kind: string) => EVENT[kind] ?? kind.replaceAll("_", " ");
export const isStrike = (kind: string) => kind.startsWith("strike_") && kind !== "strike_fixed" && kind !== "strike_timeout";

const END: Record<string, string> = {
  completed: "completed",
  ended_integrity: "ended for integrity",
  ended_by_candidate: "ended by the candidate",
};
export const endText = (r: string | null, status: string) => (r ? END[r] ?? r.replaceAll("_", " ") : status);
