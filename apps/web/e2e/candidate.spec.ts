// AC-6.5 and c1 consent: the API is mocked at the browser edge; media comes from Chromium's fake devices.
import { expect, test, type Page } from "@playwright/test";

const INVITE = {
  role_title: "Backend Engineer",
  duration_s: 900,
  candidate_name: "Asha Rao",
  status: "invited",
  consented: false,
  rules: "",
};

async function mockApi(page: Page, status = 200) {
  const calls: string[] = [];
  await page.route("**/api/i/**", async (route) => {
    const url = new URL(route.request().url());
    calls.push(`${route.request().method()} ${url.pathname}`);
    if (status !== 200) return route.fulfill({ status, json: { detail: "gone" } });
    if (url.pathname.endsWith("/join"))
      return route.fulfill({ json: { livekit_url: "wss://lk", token: "t", room: "iv-1" } });
    if (url.pathname.endsWith("/consent")) return route.fulfill({ json: { consented: true } });
    return route.fulfill({ json: INVITE });
  });
  return calls;
}

test("c1: Continue needs consent, then goes to the device check", async ({ page }) => {
  const calls = await mockApi(page);
  await page.goto("/i/tok");
  const go = page.getByRole("button", { name: "Continue" });
  await expect(page.getByRole("heading", { name: "Backend Engineer" })).toBeVisible();
  await expect(go).toBeDisabled();
  await page.getByText("I agree to an interview").click();
  await expect(go).toBeEnabled();
  await go.click();
  await expect(page).toHaveURL(/\/i\/tok\/check$/);
  expect(calls).toContain("POST /api/i/tok/consent");
  await expect(page.getByText(/\d+ questions?|question \d+ of/i)).toHaveCount(0); // no question count
});

test("c1: used or expired link shows the expired state", async ({ page }) => {
  await mockApi(page, 410);
  await page.goto("/i/tok");
  await expect(page.getByRole("heading", { name: "This link has expired" })).toBeVisible();
});

test("c2: Start stays disabled until camera and mic are both live", async ({ page }) => {
  await mockApi(page);
  await page.addInitScript(() => {
    const real = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
    navigator.mediaDevices.getUserMedia = (c) =>
      c?.audio ? new Promise((r) => setTimeout(() => r(real(c)), 1500)) : real(c);
  });
  await page.goto("/i/tok/check");
  const start = page.getByRole("button", { name: "Start interview" });
  await expect(start).toBeDisabled();
  await expect(page.getByText("Checking your camera and microphone")).toBeVisible();
  await expect(start).toBeEnabled({ timeout: 10_000 });
  await expect(page.getByText("Camera is working")).toBeVisible();
  await expect(page.getByText("Microphone is working")).toBeVisible();
  await start.click();
  await expect(page).toHaveURL(/\/i\/tok\/live$/);
});

test("c2: permission denied shows the blocked state and keeps Start disabled", async ({ page }) => {
  await mockApi(page);
  await page.addInitScript(() => {
    const real = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
    navigator.mediaDevices.getUserMedia = (c) =>
      c?.video ? Promise.reject(new DOMException("denied", "NotAllowedError")) : real(c);
  });
  await page.goto("/i/tok/check");
  await expect(page.getByRole("heading", { name: "Camera is blocked" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Start interview" })).toBeDisabled();
  await expect(page.getByRole("button", { name: "Try again" })).toBeVisible();
  await expect(page.getByText("How to allow it")).toBeVisible();
});

test("c2 mic level bars follow the microphone", async ({ page }) => {
  await mockApi(page);
  await page.goto("/i/tok/check");
  await expect(page.getByText("Microphone is working")).toBeVisible();
  await expect(page.locator(".lvl i.on").first()).toBeVisible({ timeout: 5_000 });
});
