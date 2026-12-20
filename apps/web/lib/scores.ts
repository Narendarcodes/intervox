// Pure helpers for r3: criterion scores, low confidence and the human decision.
// A criterion the model could not assess shows "Not assessed", never a zero.

export type Criterion = { id: string; name: string; weight?: number };
export type Evidence = { turn_seq: number; quote: string };
export type CriterionScore = {
  criterion: string;
  score: number | null;
  confidence: "high" | "low" | string;
  rationale?: string;
  evidence?: Evidence[];
};
export type Decision = "advance" | "hold" | "reject" | null;

export type Row = {
  id: string;
  name: string;
  weight: number;
  assessed: boolean;
  low: boolean;
  score: CriterionScore | null;
};

export function scoreFor(scores: CriterionScore[] | null | undefined, id: string): CriterionScore | null {
  if (!scores) return null;
  return scores.find((s) => s.criterion === id) ?? null;
}

export function scoreText(s: CriterionScore | null): string {
  return s && s.score != null ? `${s.score} / 4` : "Not assessed";
}

/** One row per criterion, in the role's order, whether or not it was assessed. */
export function mergeScores(criteria: Criterion[], scores: CriterionScore[] | null | undefined): Row[] {
  return criteria.map((c) => {
    const s = scoreFor(scores, c.id);
    return {
      id: c.id,
      name: c.name,
      weight: c.weight ?? 1,
      assessed: s != null && s.score != null,
      low: s?.confidence === "low",
      score: s,
    };
  });
}

const DECISION: Record<string, { label: string; tone: string }> = {
  advance: { label: "Advanced", tone: "brand" },
  hold: { label: "On hold", tone: "line" },
  reject: { label: "Rejected", tone: "line" },
};

export const decisionFor = (d: Decision | string | null) => (d ? (DECISION[d] ?? null) : null);

export const DECISION_CHOICES: { value: "advance" | "hold" | "reject"; label: string }[] = [
  { value: "advance", label: "Advance" },
  { value: "hold", label: "Hold" },
  { value: "reject", label: "Reject" },
];
