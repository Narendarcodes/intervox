import { describe, expect, it } from "vitest";
import { barsFor, rmsDb, smooth } from "./meter";

const sine = (amp: number, n = 1024) =>
  Float32Array.from({ length: n }, (_, i) => amp * Math.sin((2 * Math.PI * 440 * i) / 48_000));

describe("mic meter", () => {
  it("silence shows no bars", () => {
    expect(rmsDb(new Float32Array(1024))).toBe(-Infinity);
    expect(barsFor(rmsDb(new Float32Array(1024)), 12)).toBe(0);
  });

  it("room noise stays at zero, speech fills most of the meter", () => {
    expect(barsFor(rmsDb(sine(0.002)), 12)).toBe(0); // about -57 dBFS
    expect(barsFor(rmsDb(sine(0.1)), 12)).toBeGreaterThanOrEqual(9); // about -23 dBFS
  });

  it("louder input never shows fewer bars and never overflows", () => {
    const levels = [0.005, 0.02, 0.05, 0.2, 1].map((a) => barsFor(rmsDb(sine(a)), 12));
    expect(levels).toEqual([...levels].sort((a, b) => a - b));
    expect(barsFor(rmsDb(sine(1)), 12)).toBe(12);
  });

  it("rises at once and falls gently", () => {
    expect(smooth(2, 10, 16)).toBe(10);
    expect(smooth(10, 0, 100)).toBeCloseTo(8.2);
    expect(smooth(10, 0, 2000)).toBe(0);
  });
});
