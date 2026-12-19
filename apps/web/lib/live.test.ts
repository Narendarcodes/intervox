import { describe, expect, it } from "vitest";

import { chipFor, clock, control, isInterviewerCaption, parsePrompt, parseStrike, tileFor } from "./live";

describe("c3 live helpers", () => {
  it("parses the strike attribute and rejects junk", () => {
    expect(parseStrike('{"kind":"tab_hidden","chance":1,"seconds_left":10}')).toEqual({
      kind: "tab_hidden",
      chance: 1,
      seconds_left: 10,
    });
    for (const bad of ["", undefined, "{", '{"kind":"blur","chance":1,"seconds_left":3}', '{"kind":"mic_lost"}'])
      expect(parseStrike(bad)).toBeNull();
  });

  it("parses the prompt attribute", () => {
    expect(parsePrompt('{"kind":"probe","text":"Why?"}')).toEqual({ kind: "probe", text: "Why?" });
    expect(parsePrompt('{"kind":"goodbye","text":"Bye"}')).toBeNull();
    expect(parsePrompt("null")).toBeNull();
  });

  it("maps agent_state to the tile and the state chip", () => {
    expect(tileFor("greeting")).toBe("speaking");
    expect(tileFor("thinking")).toBe("thinking");
    expect(tileFor("interrupted")).toBe("listening");
    expect(tileFor(undefined)).toBe("listening");
    expect(chipFor("speaking", { kind: "probe", text: "x" })).toBe("Follow-up");
    expect(chipFor("speaking", { kind: "question", text: "x" })).toBe("Speaking");
    expect(chipFor("paused")).toBe("Paused");
    expect(chipFor("thinking")).toBe("Thinking");
    expect(chipFor("listening")).toBe("Listening");
  });

  it("encodes control messages and clocks", () => {
    expect(new TextDecoder().decode(control("end"))).toBe('{"action":"end"}');
    expect(clock(125.7)).toBe("02:05");
    expect(clock(-3)).toBe("00:00");
  });

  it("keeps captions to the interviewer", () => {
    const local = { identity: "cand", trackSids: ["TR_mic"] };
    expect(isInterviewerCaption("agent", { "lk.transcribed_track_id": "TR_tts" }, local)).toBe(true);
    expect(isInterviewerCaption("cand", {}, local)).toBe(false);
    expect(isInterviewerCaption("agent", { "lk.transcribed_track_id": "TR_mic" }, local)).toBe(false);
    expect(isInterviewerCaption("agent", {}, local)).toBe(true);
  });
});
