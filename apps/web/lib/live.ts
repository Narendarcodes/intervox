// Pure helpers for c3 Live: agent attributes -> what the screen shows, and the control topic.
import type { StrikeKind } from "./strikes";

export type Strike = { kind: StrikeKind; chance: number; seconds_left: number };
export type Prompt = { kind: "question" | "probe" | "repeat"; text: string };
export type Tile = "speaking" | "listening" | "thinking";

export const MAX_STRIKES = 3;
export const STRIKE_WINDOW_S = 10;
export const ENDED = new Set(["completed", "ended_integrity", "abandoned"]);
const KINDS = new Set(["tab_hidden", "mic_lost", "camera_lost"]);

function json(raw: string | undefined): Record<string, unknown> | null {
  if (!raw) return null;
  try {
    const v = JSON.parse(raw);
    return v && typeof v === "object" ? v : null;
  } catch {
    return null;
  }
}

/** Agent attribute `strike`: JSON {kind, chance, seconds_left}, or "" when no strike is showing. */
export function parseStrike(raw?: string): Strike | null {
  const v = json(raw);
  if (!v || !KINDS.has(v.kind as string)) return null;
  if (typeof v.chance !== "number" || typeof v.seconds_left !== "number") return null;
  return { kind: v.kind as StrikeKind, chance: v.chance, seconds_left: v.seconds_left };
}

/** Agent attribute `prompt`: JSON {kind, text} of the last question, follow-up or repeat. */
export function parsePrompt(raw?: string): Prompt | null {
  const v = json(raw);
  if (!v || typeof v.text !== "string" || !["question", "probe", "repeat"].includes(v.kind as string)) return null;
  return { kind: v.kind as Prompt["kind"], text: v.text };
}

const SPEAKING = new Set(["speaking", "greeting", "goodbye"]);

export function tileFor(agentState?: string): Tile {
  if (agentState && SPEAKING.has(agentState)) return "speaking";
  return agentState === "thinking" ? "thinking" : "listening";
}

export function chipFor(agentState?: string, prompt?: Prompt | null): string {
  if (agentState === "paused") return "Paused";
  const tile = tileFor(agentState);
  if (tile === "speaking") return prompt?.kind === "probe" && agentState === "speaking" ? "Follow-up" : "Speaking";
  return tile === "thinking" ? "Thinking" : "Listening";
}

export const STRIKE_COPY: Record<StrikeKind, { title: string; body: string }> = {
  tab_hidden: {
    title: "Come back to the interview tab",
    body: "The interview is paused and your clock has stopped. Return within 10 seconds and Vox will repeat the question.",
  },
  mic_lost: {
    title: "Your microphone stopped",
    body: "Allow the mic again or plug it back in within 10 seconds. Vox will repeat the question.",
  },
  camera_lost: {
    title: "Your camera stopped",
    body: "Turn your camera back on within 10 seconds. Vox will repeat the question.",
  },
};

/** Reliable payload for data topic "control". */
export const control = (action: "repeat" | "end") => new TextEncoder().encode(JSON.stringify({ action }));

export function clock(s: number): string {
  const t = Math.max(0, Math.floor(s));
  return `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`;
}

/** Captions show the interviewer only: drop anything the candidate said or that transcribes a local track. */
export function isInterviewerCaption(
  sender: string,
  attrs: Record<string, string>,
  local: { identity: string; trackSids: string[] },
): boolean {
  if (sender === local.identity) return false;
  const track = attrs["lk.transcribed_track_id"];
  return !track || !local.trackSids.includes(track);
}
