// AC-6.7: incidents from watchStrikes reach a fake agent over LiveKit on data topic "incident".
import { spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { buildSync } from "esbuild";
import { expect, test } from "@playwright/test";

import { AGENT_PYTHON } from "./agent-python";

const LK = process.env.LIVEKIT_URL ?? "";
test.skip(!LK || !process.env.LIVEKIT_API_KEY, "needs a LiveKit server and keys");

type Incident = { kind: string; on: boolean; t: number };

test("tab and camera incidents reach the agent", async ({ page }) => {
  const agent = spawn(AGENT_PYTHON, ["e2e/fake_agent.py"], {
    env: process.env,
    stdio: ["ignore", "pipe", "inherit"],
  });
  const got: Incident[] = [];
  const token = new Promise<string>((resolve) => {
    createInterface({ input: agent.stdout }).on("line", (line) => {
      const m = JSON.parse(line);
      if (m.token) resolve(m.token);
      else got.push(m);
    });
  });
  try {
    const bundle = buildSync({
      entryPoints: ["e2e/incident-entry.ts"],
      bundle: true,
      write: false,
      format: "iife",
      platform: "browser",
    }).outputFiles[0].text;
    await page.goto("/");
    await page.addScriptTag({ content: bundle });
    const t = await token;
    await page.evaluate(
      ([url, tok]) => (window as unknown as { __iv: { start: (u: string, t: string) => Promise<void> } }).__iv.start(url, tok),
      [LK, t],
    );
    await expect
      .poll(() => got.map((m) => `${m.kind}:${m.on}`).sort(), { timeout: 15_000 })
      .toEqual(["camera_lost:true", "tab_hidden:true"]);
  } finally {
    agent.kill();
  }
});
