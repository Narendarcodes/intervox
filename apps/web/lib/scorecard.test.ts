import { describe, expect, it } from "vitest";

import { clock, endText, eventText, isStrike, latency, pct, type Turn } from "./scorecard";

const t = (e2e: number | null): Turn => ({ seq: 1, speaker: "agent", text: "", interrupted: false,
  metrics: e2e == null ? null : { e2e_ms: e2e, stt_ms: null, llm_ttft_ms: null, tts_ttfb_ms: null } }); // fmt: skip

describe("scorecard helpers", () => {
  it("percentiles by nearest rank", () => {
    expect(pct([], 50)).toBeNull();
    expect(pct([300, 100, 200], 50)).toBe(200);
    expect(pct([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 95)).toBe(10);
  });
  it("latency skips unmeasured turns", () => {
    expect(latency([t(900), t(null), t(1100), t(700)])).toEqual({ measured: 3, p50: 900, p95: 1100, max: 1100 });
  });
  it("clock, strikes, copy", () => {
    expect(clock(348.9)).toBe("05:48");
    expect(isStrike("strike_tab_hidden")).toBe(true);
    expect(isStrike("strike_fixed")).toBe(false);
    expect(eventText("reconnect")).toContain("Not a pause");
    expect(endText("ended_integrity", "completed")).toBe("ended for integrity");
    expect(endText(null, "live")).toBe("live");
  });
});
