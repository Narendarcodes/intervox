// iv-8c recruiter screens: the API is mocked at the browser edge (session, list, role, invite).
import { expect, test, type Page } from "@playwright/test";

const ROWS = [
  { id: "a1", candidate_name: "Asha Rao", candidate_email: "asha@mail.com", role_title: "Backend Engineer",
    status: "evaluated", end_reason: "completed", started_at: "2026-12-19T06:00:00Z", ended_at: "2026-12-19T06:15:00Z",
    invite_expires_at: null, criteria_count: 5, weighted_score: 3.2, assessed_count: 4, decision: null },
  { id: "k2", candidate_name: "Karan Singh", candidate_email: null, role_title: "Data Analyst",
    status: "completed", end_reason: "ended_integrity", started_at: "2026-12-18T12:00:00Z", ended_at: "2026-12-18T12:10:00Z",
    invite_expires_at: null, criteria_count: 4, weighted_score: null, assessed_count: null, decision: null },
  { id: "d3", candidate_name: "Divya Nair", candidate_email: "divya@mail.com", role_title: "Backend Engineer",
    status: "invited", end_reason: null, started_at: null, ended_at: null,
    invite_expires_at: "2026-12-25T06:00:00Z", criteria_count: 5, weighted_score: null, assessed_count: null, decision: null },
]; // fmt: skip

const ROLE_ROW = {
  id: "r9", title: "Backend Engineer", jd: "Own the payments ledger.", duration_s: 900,
  criteria: [
    { id: "c1", name: "Scaling", description: "", weight: 2, anchors: [] },
    { id: "c2", name: "Debugging", description: "", weight: 1, anchors: [] },
    { id: "c3", name: "Trade-offs", description: "", weight: 1, anchors: [] },
  ],
  questions: [{ id: "q1", text: "How did you scale it?", criteria: ["c1"], weight: 1 }],
  created_at: "2026-12-20T09:00:00Z",
}; // fmt: skip

async function mockApi(page: Page, { signedIn = true } = {}) {
  const calls: { method: string; path: string; body: unknown }[] = [];
  let session = signedIn;
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const path = new URL(req.url()).pathname.replace(/^\/api/, "");
    calls.push({ method: req.method(), path, body: req.postDataJSON?.() ?? null });
    if (path === "/auth/session" && req.method() === "POST") {
      const ok = (req.postDataJSON() as { passcode: string }).passcode === "right";
      if (ok) session = true;
      return route.fulfill(ok ? { status: 204 } : { status: 401, json: { detail: "That passcode didn't work." } });
    }
    if (!session) return route.fulfill({ status: 401, json: { detail: "Recruiter sign-in required." } });
    if (path === "/interviews") return route.fulfill({ json: { interviews: ROWS } });
    if (path === "/roles" && req.method() === "GET")
      return route.fulfill({ json: { roles: [ROLE_ROW, { ...ROLE_ROW, id: "r5", title: "Data Analyst" }] } });
    if (path === "/roles" && req.method() === "POST") return route.fulfill({ status: 201, json: { id: "r9" } });
    if (path === "/roles/r9" && req.method() === "GET") return route.fulfill({ json: ROLE_ROW });
    if (path === "/roles/r9" && req.method() === "PUT")
      return route.fulfill({ json: { ...ROLE_ROW, ...(req.postDataJSON() as object) } });
    if (path === "/roles/r9" && req.method() === "DELETE") return route.fulfill({ status: 204 });
    if (path === "/roles/r5" && req.method() === "DELETE")
      return route.fulfill({ status: 409, json: { detail: "This role has interviews and cannot be deleted." } });
    if (path === "/roles/r9/invites")
      return route.fulfill({ status: 201, json: { token: "tok9", url: "https://iv.example/i/tok9", expires_at: "2026-12-26T09:00:00Z" } });
    return route.fulfill({ status: 404, json: { detail: "Not found." } });
  });
  return calls;
}

test("r0: signed-out recruiter lands on sign-in; a wrong passcode shows the error", async ({ page }) => {
  await mockApi(page, { signedIn: false });
  await page.goto("/recruiter");
  await expect(page).toHaveURL(/\/recruiter\/sign-in/);
  await page.getByLabel("Passcode").fill("wrong");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("That passcode didn't work.")).toBeVisible();
  await page.getByLabel("Passcode").fill("right");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Interviews" })).toBeVisible();
});

test("r1: list shows status, score as k of n, and filters by tab and search", async ({ page }) => {
  await mockApi(page);
  await page.goto("/recruiter");
  const rows = page.locator("tbody tr");
  await expect(rows).toHaveCount(3);
  await expect(rows.nth(0)).toContainText("Ready");
  await expect(rows.nth(0)).toContainText("3.2");
  await expect(rows.nth(0)).toContainText("4 of 5");
  await expect(rows.nth(1)).toContainText("Ended: integrity");
  await expect(rows.nth(2)).toContainText("expires 25 Dec");
  await page.getByRole("button", { name: /In progress/ }).click();
  await expect(rows).toHaveCount(1);
  await page.getByRole("button", { name: /All/ }).click();
  await page.getByPlaceholder("Search candidates").fill("karan");
  await expect(rows).toHaveCount(1);
  await rows.first().click();
  await expect(page).toHaveURL(/\/recruiter\/interviews\/k2$/);
});

test("r2: create a role, then an invite link with Copy", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  const calls = await mockApi(page);
  await page.goto("/recruiter/roles/new");
  await page.getByLabel("Role title").fill("Backend Engineer");
  await page.getByLabel("Job description").fill("Own the payments ledger.");
  for (const [i, name] of ["Scaling", "Debugging", "Trade-offs"].entries())
    await page.getByLabel(`Criterion ${i + 1} name`).fill(name);
  await page.getByLabel("Question 1").fill("How did you scale it?");
  await page.getByRole("button", { name: "Scaling", exact: true }).click();
  await page.getByRole("button", { name: "Create role" }).click();
  await expect(page.getByText("Created", { exact: true })).toBeVisible();
  const sent = calls.find((c) => c.path === "/roles")?.body as Record<string, unknown>;
  expect(sent).toMatchObject({ title: "Backend Engineer", duration_s: 900 });
  expect((sent.questions as { criteria: string[] }[])[0].criteria).toEqual(["c1"]);
  await page.getByLabel("Name", { exact: true }).fill("Asha Rao");
  await page.getByRole("button", { name: "Create link" }).click();
  await expect(page.getByLabel("Invite link")).toHaveValue("https://iv.example/i/tok9");
  await expect(page.getByText("Expires on 26 Dec")).toBeVisible();
  await page.getByRole("button", { name: "Copy" }).click();
  await expect(page.getByRole("button", { name: "Copied" })).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe("https://iv.example/i/tok9");
});

test("r3: edit a role, delete an unused one, and a used role refuses", async ({ page }) => {
  const calls = await mockApi(page);
  page.on("dialog", (d) => d.accept());
  await page.goto("/recruiter/roles");
  await expect(page.getByRole("heading", { name: "Backend Engineer" })).toBeVisible();

  await page.getByRole("link", { name: "Edit" }).first().click();
  await expect(page).toHaveURL(/\/recruiter\/roles\/r9\/edit$/);
  await expect(page.getByLabel("Role title")).toHaveValue("Backend Engineer");
  await page.getByLabel("Role title").fill("Platform Engineer");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page).toHaveURL(/\/recruiter\/roles$/);
  const put = calls.find((c) => c.method === "PUT" && c.path === "/roles/r9");
  expect(put?.body).toMatchObject({ title: "Platform Engineer", duration_s: 900 });

  const used = page.locator(".card", { hasText: "Data Analyst" });
  await used.getByRole("button", { name: "Delete" }).click();
  await expect(page.getByText("This role has interviews and cannot be deleted.")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Data Analyst" })).toBeVisible();

  const free = page.locator(".card", { hasText: "Backend Engineer" });
  await free.getByRole("button", { name: "Delete" }).click();
  await expect(page.getByRole("heading", { name: "Backend Engineer" })).toHaveCount(0);
  expect(calls.some((c) => c.method === "DELETE" && c.path === "/roles/r9")).toBe(true);
});
