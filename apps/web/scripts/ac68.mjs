// AC-6.8 smoke driver (see scripts/ac-6.8-smoke.sh): real API, real LiveKit, Chromium fake media.
import { chromium } from "@playwright/test";
import { buildSync } from "esbuild";

const [base, token, out] = process.argv.slice(2);
const log = (...a) => console.log(new Date().toISOString(), ...a);
const browser = await chromium.launch({
  args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"],
});
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
page.setDefaultTimeout(60_000);
let joined;
page.on("response", async (r) => {
  if (!r.url().endsWith("/join")) return;
  joined = await r.json();
  log("join", r.status(), "room", joined.room, "token", joined.token ? "issued" : "missing");
});
try {
  await page.goto(`${base}/i/${token}`);
  await page.getByText("I agree to an interview").click();
  await page.screenshot({ path: `${out}/c1.png` });
  log("c1 consent ticked");
  await page.getByRole("button", { name: "Continue" }).click();
  await page.waitForURL(/\/check$/);
  await page.getByText("Camera is working").waitFor();
  await page.getByText("Microphone is working").waitFor();
  await page.screenshot({ path: `${out}/c2.png` });
  log("c2 camera and microphone working");
  await page.getByRole("button", { name: "Start interview" }).click();
  await page.waitForURL(/\/live$/);
  log("start -> /live");
  const bundle = buildSync({
    entryPoints: ["scripts/lk-connect-entry.ts"],
    bundle: true,
    write: false,
    format: "iife",
  }).outputFiles[0].text;
  await page.addScriptTag({ content: bundle });
  const state = await page.evaluate(([u, t]) => window.lkConnect(u, t), [joined.livekit_url, joined.token]);
  log("livekit", state);
  log(state.startsWith("connected") ? "AC-6.8 PASSED" : "AC-6.8 FAILED");
} catch (e) {
  log("AC-6.8 FAILED", String(e).split("\n")[0]);
  await page.screenshot({ path: `${out}/fail.png` });
  process.exitCode = 1;
} finally {
  await browser.close();
}
