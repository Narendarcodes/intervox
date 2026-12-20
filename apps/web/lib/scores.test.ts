import { describe, expect, it } from "vitest";

import { decisionFor, mergeScores, scoreFor, scoreText } from "./scores";

const CRITERIA = [
  { id: "c1", name: "Performance", weight: 2 },
  { id: "c2", name: "Design", weight: 1 },
  { id: "c3", name: "Ownership", weight: 1 },
];

const SCORES = [
  { criterion: "c1", score: 3.5, confidence: "high", rationale: "Concrete.", evidence: [{ turn_seq: 2, quote: "batching writes" }] },
  { criterion: "c2", score: null, confidence: "low", rationale: "", evidence: [] },
];

describe("scoreFor", () => {
  it("finds the stored score by criterion id", () => {
    expect(scoreFor(SCORES, "c1")?.score).toBe(3.5);
  });
  it("returns null for a criterion that was never scored", () => {
    expect(scoreFor(SCORES, "c3")).toBeNull();
  });
  it("returns null when there is no evaluation at all", () => {
    expect(scoreFor(null, "c1")).toBeNull();
  });
});

describe("scoreText", () => {
  it("shows the score out of four when assessed", () => {
    expect(scoreText(SCORES[0])).toBe("3.5 / 4");
  });
  it("says not assessed rather than inventing a number", () => {
    expect(scoreText(SCORES[1])).toBe("Not assessed");
    expect(scoreText(null)).toBe("Not assessed");
  });
});

describe("mergeScores", () => {
  it("keeps every criterion, scored or not, in order", () => {
    const rows = mergeScores(CRITERIA, SCORES);
    expect(rows.map((r) => r.id)).toEqual(["c1", "c2", "c3"]);
  });
  it("marks the low-confidence and unassessed rows honestly", () => {
    const [first, second, third] = mergeScores(CRITERIA, SCORES);
    expect(first.assessed).toBe(true);
    expect(first.low).toBe(false);
    expect(second.assessed).toBe(false);
    expect(second.low).toBe(true);
    expect(third.assessed).toBe(false);
    expect(third.low).toBe(false);
  });
  it("a criterion missing from the evaluation is unassessed, not zero", () => {
    expect(mergeScores(CRITERIA, []).every((r) => !r.assessed)).toBe(true);
  });
});

describe("decisionFor", () => {
  it("maps the stored decision to a label", () => {
    expect(decisionFor("advance")).toEqual({ label: "Advanced", tone: "brand" });
    expect(decisionFor("reject")).toEqual({ label: "Rejected", tone: "line" });
    expect(decisionFor("hold")).toEqual({ label: "On hold", tone: "line" });
  });
  it("has no label before a decision is made", () => {
    expect(decisionFor(null)).toBeNull();
  });
});
