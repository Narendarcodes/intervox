# Demo recording script (spec iv-10)

A 3–5 minute screen recording, one take, target ≈ 4:30. It shows: recruiter sign-in →
role → invite → candidate consent + device check → live interview with a barge-in, a
follow-up and one strike fixed → end → scorecard with evidence → ops latency →
architecture. Timings are a guide; the beats inside step 5 can flex.

## Before you record (not in the video)

- Stack up and healthy: `docker compose up -d db livekit`, migrations
  (`cd services/api && uv run alembic upgrade head`), then `.\scripts\dev-local.ps1 up`.
  `.\scripts\dev-local.ps1 status` should show ports 3000, 8000, 5432, 7880 listening.
- `.env` has working `GNANI_API_KEY` and `LLM_API_KEY` (credits left), `WEB_ORIGIN=http://localhost:3000`,
  and `RECRUITER_PASSCODE_HASH` for the dev passcode `testpass`.
- **Seed the demo role before recording** (the role builder's length dropdown starts at
  10 min; the 5-minute role comes from the API):

  ```powershell
  $env:DEV_PASSCODE="testpass"
  services/api/.venv/Scripts/python.exe scripts/seed-demo.py
  ```

  It prints the candidate link — keep it handy. It creates the role "Backend Engineer
  (demo)" (5 criteria, 3 questions, 5 min) plus one invite; step 3 creates a fresh
  invite on camera anyway, so the seeded one is a spare.
- Camera + mic working, quiet room, notifications off. The live page enters fullscreen
  on the first click — plan the alt-tab in step 5e around that.
- Know the strike rules so you can narrate them correctly: tab hidden / mic lost /
  camera lost → the interview pauses and a **10-second** window starts; return in time
  and the strike is fixed; miss it and the interview ends (`ended_integrity`).
  **3 strikes** end the interview. A connection drop is *not* a strike (10-min rejoin
  window). Window blur alone deliberately does not count — the tab must be hidden.
- Rehearse once. After the real run, capture the metrics for AC-10.1: note the run date
  and the p50/p95 from the ops page (step 8) in the run log.

## Timeline

### Step 1 — Recruiter sign-in (0:00–0:15)

- **Where:** http://localhost:3000/recruiter/sign-in
- **Do:** type the passcode (`testpass`), click **Sign in**.
- **Say:** "Recruiters sign in with a shared team passcode."
- **Expected:** lands on the Interviews list (`/recruiter`) with the tabs All / Ready to
  review / Decided / In progress / Closed and a **New role** button.

### Step 2 — Choose the role (0:15–0:35)

- **Where:** click **Roles** (or go to http://localhost:3000/recruiter/roles).
- **Do:** point at the seeded row "Backend Engineer (demo)" — it reads
  "5 min · 5 criteria · 3 questions". Optionally click **Edit** to flash the criteria
  chips and questions, then back.
- **Say:** "The recruiter defines the role, the weighted criteria and the questions.
  This one is a five-minute technical screen with five criteria."
- **Expected:** the role row with its criteria chips.
- **Alternative (create live on camera):** **New role** → fill title, JD, length,
  questions and criteria (**Add question** / **Add criterion**) → **Create role**.
  Note: the length dropdown offers 10/15/20/30 min only, so a UI-created role is 10 min
  minimum — fine, because step 6 ends the interview early. If `LLM_API_KEY` is set,
  **Draft with AI** fills criteria and questions from the JD first.

### Step 3 — Create the invite (0:35–0:50)

- **Where:** on the role row in `/recruiter/roles`, click **Invite** (opens the invite
  panel inline).
- **Do:** type the candidate name (e.g. "Demo Candidate"), click **Create 1 link**,
  then **Copy** next to the link.
- **Say:** "One link per candidate. It works once and expires."
- **Expected:** the panel confirms "1 link created. Each works once and stops working
  when that interview is completed or after <date>", with the read-only link and a
  **Copy** button. (Or use the link printed by the seed script.)

### Step 4 — Candidate: consent + device check (0:50–1:20)

- **Where:** open the candidate link in a separate window or profile:
  `http://localhost:3000/i/<token>`
- **Do:** show the disclosure ("A 5-minute video interview with Vox, our AI…" and the
  rules under "Before you start"), tick the consent checkbox ("I agree to an interview
  with an AI interviewer, to my answers being transcribed and reviewed, and to the rules
  above."), click **Continue**. On the check page, allow camera + microphone when the
  browser asks, say a few words so the mic-level bars move, then click **Start interview**.
- **Say:** "The candidate sees the AI disclosure and consents before anything starts —
  no consent, no token; the API answers 409."
- **Expected:** consent is stored; the check page shows Camera and Microphone OK and
  **Start interview** stays disabled until both tracks are live; clicking it joins the
  live room and Vox joins within a few seconds.

### Step 5 — Live interview (1:20–2:50)

- **Where:** `/i/<token>/live` (fullscreen). Header: LIVE chip + timer and **End
  interview**; the Vox orb ("Vox — AI interviewer") and your own video ("You"); the
  question card ("Current question" + time left); controls: camera/mic toggles and
  **Repeat question**.
- **5a — Answer one question (1:20–1:40).** When Vox asks the first question, answer
  out loud for 15–20 s with a real example (numbers help the eval).
  **Say:** "Vox asks one question at a time and listens."
  **Expected:** the state chip moves Listening → Thinking → Speaking as Vox considers
  and replies, and each question appears in the question card. (There are no live
  captions by design — the transcript is on the recruiter's scorecard.)
- **5b — Barge-in (1:40–1:50).** While Vox is speaking, start talking over it.
  **Say:** "Watch — I can talk over Vox and it stops immediately."
  **Expected:** Vox stops mid-sentence (under ~300 ms) and the state chip switches to
  Listening — your turn. The interrupted agent turn is saved as interrupted, and the ops
  page later counts this under "Times the candidate spoke over Vox".
- **5c — Follow-up (1:50–2:00).** Give a deliberately shallow answer ("it was fine, we
  scaled it") so Vox probes.
  **Say:** "A shallow answer gets a follow-up, not a moved-on."
  **Expected:** the question card label switches to "Follow-up" and Vox asks for
  specifics. (Max 2 probes per question. If Vox moves on instead, don't fight it — skip
  this beat.)
- **5d — Repeat (2:00–2:10).** Click **Repeat question**.
  **Say:** "The candidate can ask Vox to repeat — the button, or just saying 'could you
  repeat that?'."
  **Expected:** Vox re-asks the current question.
- **5e — Strike, fixed (2:10–2:35).** Alt-tab away from the interview tab (or minimize
  the browser) so the tab is actually hidden.
  **Say:** "Leaving the tab pauses the interview and starts a ten-second countdown."
  **Expected:** within about a second, a full-screen overlay: "Come back to the
  interview tab", a countdown from 10 seconds, "Chance 1 of 3"; the clock stops. Return
  within ~5 seconds (alt-tab back).
  **Expected on return:** the overlay disappears, Vox repeats the question, and the
  event is logged as fixed — the scorecard will show "Left the interview tab. Interview
  paused." followed by "Back on track. Interview resumed."
  **Warning:** stay away past 10 s and the interview ends for integrity; a third strike
  ends it too. If no overlay appears, the browser did not mark the tab hidden — minimize
  the window or fully cover it; window blur alone deliberately does not count.

### Step 6 — End the interview (2:50–3:00)

- **Do:** click **End interview** (top right).
- **Say:** "The candidate can always end the interview."
- **Expected:** Vox stops; the end overlay appears ("That's the interview. Thank you." /
  "The interview has ended"); the scorecard will show the end reason "ended by the
  candidate".

### Step 7 — Scorecard with evidence (3:00–3:30)

- **Where:** back in the recruiter window → http://localhost:3000/recruiter. Within
  seconds the row moves to **Ready to review** (the eval worker runs two scoring passes
  and verifies every quote). Click the candidate row → `/recruiter/interviews/<id>`.
- **Say:** "Every score cites exact quotes from the transcript. Criteria without
  evidence show 'not assessed'. Integrity events are listed separately and never change
  the score."
- **Do:** point at: the score chip ("X.X · N of M assessed"); a criterion with its
  rationale and an evidence quote ("…" turn N); the **Integrity** section (your
  barge-in "Spoke over Vox." and the strike pair from 5e, marked "Never changes a
  score"); **Response time** (Median / 95th percentile / Slowest); the **Transcript**
  ("Only you can see this").
- **Optional:** record the human decision — type a note, click **Advance** / **Hold** /
  **Reject** (saved once; a second save is refused).
- **Expected:** if the row still says "Not scored yet", wait a few seconds and reload —
  the eval worker polls.

### Step 8 — Ops latency page (3:30–3:50)

- **Where:** from the scorecard click **How it ran** → `/recruiter/ops/<id>` ("How the
  conversation ran").
- **Say:** "Per-interview ops: response speed, interruptions, pauses."
- **Do:** point at **Response speed** (Typical wait = e2e p50, Slowest tenth of replies
  = p95, over-budget turns, share the candidate spoke), **How it went** (questions asked,
  follow-ups asked, "Times the candidate spoke over Vox" ≥ 1 from 5b, connection drops),
  and **Pauses and silences** (Pauses = 1 from 5e, time used).
- **Expected:** real numbers from this run. If the page says metrics are not ready, the
  eval has not finished — wait a few seconds and reload. Note the p50/p95 and the date
  for the run log (AC-10.1).

### Step 9 — Architecture (3:50–4:15)

- **Where:** http://localhost:3000/architecture
- **Status at the time of writing:** the page exists in the working tree (spec iv-9,
  uncommitted) with sections for the system diagram, engine state machine, data model,
  latency budget, strike rules and the 10k design. Its latency numbers are tagged
  **design targets** until a real run is recorded — measured p50/p95 with the run date
  get added after a demo run (AC-9.2). If the page is not building when you record, fall
  back to **DESIGN.md** §6/§7/§22/§13 and say so out loud.
- **Do:** walk the page top to bottom: system diagram → engine state machine → data
  model → latency budget (point at the p50 target and the "design target" tags) → strike
  rules (the 10-second window, 3 strikes) → **Scaling to 10k concurrent interviews**.
- **Say:** "Every number here is tagged — design target, in-code constant, or measured.
  The path to 10k concurrent interviews is documented — stateless workers, all state in
  Postgres — but it is designed, not built."

## After the recording

- Trim to 3–5 min and check every goal step is visible (AC-10.2): role → consent +
  device check → barge-in + follow-up + one strike fixed → scorecard with evidence →
  ops latency → architecture.
- Attach the run log with the date and the measured p50/p95 (AC-10.1).
- Known limits are listed in README.md ("Known limits") — mention them if asked (AC-10.3).

## If something goes wrong

- **Live page shows "Connection problem":** check LiveKit (:7880) and the agent log
  (`.dev-logs/agent.log`); the agent must be registered on the local LiveKit.
- **No audio from Vox:** check `GNANI_API_KEY` credits and `.dev-logs/agent.log`.
- **Scorecard stays "Not scored yet":** check the eval worker log
  (`.dev-logs/eval-worker.log`) and `LLM_API_KEY`.
- **Strike overlay did not appear on alt-tab:** the tab was not hidden — minimize or
  fully cover the browser window (window blur alone is ignored by design).
