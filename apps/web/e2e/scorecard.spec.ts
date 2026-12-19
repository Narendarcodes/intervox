// iv-8d r3 scorecard: API mocked at the browser edge.
import { expect, test } from "@playwright/test";

const DETAIL = {
  interview: { id: "a1", candidate_name: "Asha Rao", status: "completed", end_reason: "ended_integrity",
    started_at: "2026-12-19T06:00:00Z", ended_at: "2026-12-19T06:14:12Z", duration_s: 852, role_title: "Backend Engineer",
    criteria: [{ id: "c1", name: "Scaling" }, { id: "c2", name: "Debugging" }, { id: "c3", name: "Trade-offs" }] },
  turns: [
    { seq: 1, speaker: "agent", text: "Tell me about a system you scaled.", interrupted: false, metrics: null },
    { seq: 2, speaker: "candidate", text: "We split the orders table by month.", interrupted: false,
      metrics: { e2e_ms: 950, stt_ms: 200, llm_ttft_ms: 400, tts_ttfb_ms: 300 } },
  ],
  session_events: [
    { kind: "strike_tab_hidden", at: "2026-12-19T06:05:48Z", detail: null },
    { kind: "reconnect", at: "2026-12-19T06:09:40Z", detail: null },
  ],
  strikes: 1,
  evaluation: null,
}; // fmt: skip

test("r3: transcript, response time, integrity and end reason; not scored yet", async ({ page }) => {
  await page.route("**/api/interviews/a1", (r) => r.fulfill({ json: DETAIL }));
  await page.goto("/recruiter/interviews/a1");
  await expect(page.getByRole("heading", { name: "Asha Rao" })).toBeVisible();
  await expect(page.getByText(/ended for integrity/)).toBeVisible();
  await expect(page.getByText("Not scored yet").first()).toBeVisible();
  await expect(page.getByText("We split the orders table by month.")).toBeVisible();
  await expect(page.getByText("Only you can see this")).toBeVisible();
  await expect(page.getByText("950 ms").first()).toBeVisible();
  await expect(page.getByText("05:48")).toBeVisible();
  await expect(page.getByText("Left the interview tab. Interview paused.")).toBeVisible();
  await expect(page.getByText("1 pause.", { exact: false })).toBeVisible();
});

test("r3: signed-out goes to sign-in", async ({ page }) => {
  await page.route("**/api/interviews/a1", (r) => r.fulfill({ status: 401, json: { detail: "x" } }));
  await page.goto("/recruiter/interviews/a1");
  await expect(page).toHaveURL(/\/recruiter\/sign-in/);
});
