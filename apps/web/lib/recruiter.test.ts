import { describe, expect, it } from "vitest";

import { initials, status, type Row } from "./recruiter";

const row = (p: Partial<Row>): Row => ({
  id: "1", candidate_name: "Asha Rao", candidate_email: null, role_title: "R", status: "invited", end_reason: null,
  started_at: null, ended_at: null, invite_expires_at: null, criteria_count: 4, weighted_score: null,
  assessed_count: null, decision: null, ...p,
}); // fmt: skip

describe("recruiter status chip", () => {
  it("integrity end wins over status", () => {
    expect(status(row({ status: "completed", end_reason: "ended_integrity" }))).toMatchObject({ label: "Ended: integrity", tab: "closed" });
  });
  it("decision, then status", () => {
    expect(status(row({ status: "evaluated", decision: "advance" }))).toMatchObject({ label: "Advance", tab: "decided" });
    expect(status(row({ status: "evaluated" })).label).toBe("Ready");
    expect(status(row({ status: "completed" })).label).toBe("Not scored yet");
    expect(status(row({ status: "consented" })).tab).toBe("progress");
  });
  it("initials", () => expect(initials("asha  rao kumar")).toBe("AR"));
});
