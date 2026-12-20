// iv-4f c3 Live against a real LiveKit room: a fake agent sets attributes, sends a caption and logs control packets.
import { spawn } from "node:child_process";
import { mkdirSync } from "node:fs";
import { createInterface } from "node:readline";
import { expect, test } from "@playwright/test";

import { AGENT_PYTHON } from "./agent-python";

const LK = process.env.LIVEKIT_URL ?? "";
test.skip(!LK || !process.env.LIVEKIT_API_KEY, "needs a LiveKit server and keys");
const SHOTS = process.env.AC_4F_DIR ?? "test-results";

test("c3: agent state, captions, strike sheet, repeat and end over LiveKit", async ({ page }) => {
  const agent = spawn(AGENT_PYTHON, ["e2e/fake_agent.py"], {
    env: { ...process.env, FAKE_AGENT_LIVE: "1" },
    stdio: ["ignore", "pipe", "inherit"],
  });
  const got: string[] = [];
  const token = new Promise<string>((resolve) => {
    createInterface({ input: agent.stdout }).on("line", (line) => {
      const m = JSON.parse(line);
      if (m.token) resolve(m.token);
      else if (m.action) got.push(m.action);
    });
  });
  try {
    await page.route("**/api/i/**", (route) =>
      route.fulfill({ json: { role_title: "Backend Engineer", duration_s: 900, candidate_name: "Asha Rao", status: "live", consented: true, rules: "" } }),
    );
    const t = await token;
    await page.goto("/");
    await page.evaluate(([url, tok]) => sessionStorage.setItem("iv:tok", JSON.stringify({ livekit_url: url, token: tok, room: "r" })), [LK, t]);
    await page.goto("/i/tok/live");
    await expect(page.getByText("Follow-up").first()).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText("Where would that state live with ten servers?").first()).toBeVisible();
    await page.waitForTimeout(3000); // the fake agent sends a caption 1.5 s after join
    await expect(page.getByText("Hi Asha, I'm Vox.")).toHaveCount(0); // round 10: no captions
    await expect(page.getByRole("button", { name: "Captions" })).toHaveCount(0);
    await expect(page.getByText(/of 5|questions/)).toHaveCount(0);
    mkdirSync(SHOTS, { recursive: true });
    await page.screenshot({ path: `${SHOTS}/c3-live.png` });

    await page.getByRole("button", { name: "Repeat question" }).click();
    await expect(page.getByRole("alertdialog")).toContainText("Come back to the interview tab");
    await expect(page.getByRole("alertdialog")).toContainText("Chance 1 of 3");
    await page.screenshot({ path: `${SHOTS}/c3-strike.png` });
    await expect(page.getByRole("alertdialog")).toHaveCount(0, { timeout: 10_000 });

    await page.getByRole("button", { name: "End interview" }).click();
    await expect(page.getByText("That's the interview. Thank you.")).toBeVisible({ timeout: 10_000 });
    expect(got).toEqual(["repeat", "end"]);
  } finally {
    agent.kill();
  }
});
