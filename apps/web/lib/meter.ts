// c2 mic meter: loudness (RMS, dBFS) mapped onto bars; rises at once, falls gently.
export const FLOOR_DB = -55; // room noise stays at zero bars
export const CEIL_DB = -15; // normal speech fills most of the meter

export function rmsDb(samples: Float32Array): number {
  let sum = 0;
  for (const s of samples) sum += s * s;
  const rms = Math.sqrt(sum / Math.max(1, samples.length));
  return rms > 0 ? 20 * Math.log10(rms) : -Infinity;
}

export function barsFor(db: number, bars: number): number {
  const x = (db - FLOOR_DB) / (CEIL_DB - FLOOR_DB);
  return Number.isFinite(x) ? Math.max(0, Math.min(bars, Math.round(x * bars))) : 0;
}

/** Rise to the target at once; fall by at most `fallPerSec` bars per second. */
export function smooth(prev: number, target: number, dtMs: number, fallPerSec = 18): number {
  return target >= prev ? target : Math.max(target, prev - (fallPerSec * dtMs) / 1000);
}
