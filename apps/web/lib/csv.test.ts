import { describe, expect, it } from "vitest";

import { parseCandidates } from "./csv";

describe("parseCandidates", () => {
  it("reads a header row with name and email", () => {
    const { candidates } = parseCandidates("name,email\nAsha Rao,asha@example.com\nRavi Kumar,ravi@example.com");
    expect(candidates).toEqual([
      { candidate_name: "Asha Rao", candidate_email: "asha@example.com" },
      { candidate_name: "Ravi Kumar", candidate_email: "ravi@example.com" },
    ]);
  });

  it("accepts the snake_case headers the API uses", () => {
    const { candidates } = parseCandidates("candidate_name,candidate_email\nA,a@b.com");
    expect(candidates[0]).toEqual({ candidate_name: "A", candidate_email: "a@b.com" });
  });

  it("accepts two bare columns in name, email order", () => {
    const { candidates } = parseCandidates("A,a@b.com\nB,b@b.com");
    expect(candidates).toHaveLength(2);
    expect(candidates[1].candidate_name).toBe("B");
  });

  it("keeps quoted commas in a name", () => {
    const { candidates } = parseCandidates('name,email\n"Rao, Asha",asha@example.com');
    expect(candidates[0].candidate_name).toBe("Rao, Asha");
  });

  it("unescapes doubled quotes", () => {
    const { candidates } = parseCandidates('name,email\n"Asha ""A"" Rao",a@b.com');
    expect(candidates[0].candidate_name).toBe('Asha "A" Rao');
  });

  it("handles CRLF, blank lines and surrounding spaces", () => {
    const { candidates } = parseCandidates("name,email\r\n\r\n  Asha  , asha@example.com \r\n");
    expect(candidates).toEqual([{ candidate_name: "Asha", candidate_email: "asha@example.com" }]);
  });

  it("counts rows with nothing in them instead of inventing a candidate", () => {
    const { candidates, skipped } = parseCandidates("name,email\n,,\nA,a@b.com");
    expect(candidates).toHaveLength(1);
    expect(skipped).toBe(1);
  });

  it("passes a row with a name but no email through, so the API can report it", () => {
    const { candidates } = parseCandidates("name,email\nAsha,");
    expect(candidates[0]).toEqual({ candidate_name: "Asha", candidate_email: "" });
  });

  it("returns nothing for empty input", () => {
    expect(parseCandidates("   ")).toEqual({ candidates: [], skipped: 0 });
  });

  it("finds the email column even when it comes first", () => {
    const { candidates } = parseCandidates("email,name\na@b.com,Asha");
    expect(candidates[0]).toEqual({ candidate_name: "Asha", candidate_email: "a@b.com" });
  });
});
