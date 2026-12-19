# Intervox PRD

Status: **draft v1, 19 Dec 2026. Waiting for the owner's sign-off.** Once signed off, this file is the product source of truth. `docs/DECISIONS.md` keeps the history of why each choice was made; where the two differ, this file wins. `DESIGN.md` covers how the product is built and how it looks.

## 1. Product in one line
Intervox is an AI voice interviewer. A recruiter sends a candidate a link, the candidate takes a live spoken interview with Vox in the browser, and the recruiter gets an evidence-backed scorecard.

## 2. Users and goals
| User | Goal | Success looks like |
|---|---|---|
| Candidate | Take a fair interview that feels like a real conversation | Vox answers within about 1 to 2 s, stops when the candidate interrupts, asks sensible follow-ups, and the rules are clear before the interview starts |
| Recruiter | Screen candidates without sitting in on every call | A scorecard where every score is backed by a quote, plus a strike timeline, and the hire decision stays with the recruiter |

Priority order: **1. natural voice conversation** (latency, barge-in, follow-ups). **2. evaluation quality.**

## 3. Scope (MVP for the Sun 20 Dec 2026, 20:00 IST submission)

### 3.1 Candidate flow
1. **c1 Invite and consent** (`/i/[token]`): shows the role, how long it takes and the rules (camera, mic, tab, strikes, no recording). The candidate must agree before going on. A resume upload is optional.
2. **c2 Device check** (`/i/[token]/check`): asks for camera and microphone. Start stays disabled until both tracks are live. The mic level shows as bars only, never numbers.
3. **c3 Live interview** (`/i/[token]/live`): a video-call layout.
   - **Shown:** the role, a LIVE elapsed timer, an End interview button, a large Vox voice tile (monogram, waveform, state chip: Speaking, Listening, Thinking, Follow-up, Paused) and the candidate's self-view in the bottom right.
   - **Controls:** Camera status, Mic status, Repeat question.
   - **Side card:** the current question or follow-up as text, plus time left in the interview.
   - **Not shown:** no captions, no transcript of any kind (round 10), no question count or progress steps, no Mute button.
4. **Ending:** a "That's the interview" sheet. The candidate gets no AI feedback; the recruiter decides and sends the email.

### 3.2 Interview behaviour
- **Shape:** each role has a time budget (default 15 min; the demo role is 5 min) and an ordered question list (default up to 5). How many questions get asked depends on the time, so the count is never shown.
- **Greeting:** Vox opens with a greeting, then asks question 1.
- **Follow-ups:** Vox probes only when an answer is shallow or a target criterion is still uncovered. At most 2 probes per question, and none once the question is over its time budget.
- **Barge-in:** when the candidate starts talking, Vox stops within 300 ms. The goodbye cannot be interrupted.
- **Repeat:** the button or a spoken "repeat" replays the current question and does not use up a probe.
- **Time:** at 100% of the budget, the answer in progress finishes and then the interview closes. At 110% it is cut off.
- **Candidate ends early:** the interview is saved as completed, reason `ended_by_candidate`. It is still evaluated, and the recruiter sees "Ended early".

### 3.3 Integrity rules (strikes)
- Only three things count as an incident: **the tab is hidden** (visibilitychange; a window blur does not count), **the mic is lost**, or **the camera is lost**. There is no face or eye tracking in the MVP.
- On an incident:
  - Vox stops and the interview clock pauses.
  - A sheet shows the reason, a 10 s countdown and "Chance n of 3".
  - If the candidate fixes it in time, the current question repeats and any partial answer is kept.
- A third incident, or one not fixed within 10 s, ends the interview as `ended_integrity`. Answers given so far are still evaluated.
- During a hold, an incident of a different kind costs another chance; a repeat of the same kind does not.
- **A network drop is not a strike.** A reconnect sheet appears, the candidate has 10 minutes to rejoin, and the same question is repeated. A worker crash resumes from the last checkpoint.

### 3.4 Recruiter (iv-8)
- Sign-in uses the ADR-006 session, which replaces the passcode header.
- **Screens:** interviews list, create role (JD, then LLM-suggested questions and 3 to 5 weighted criteria with 1 to 4 anchors, which the recruiter edits and locks), scorecard with a decision, and an ops page with metrics.
- **Transcript:** visible to the recruiter only.

### 3.5 Evaluation (iv-7)
- **Scoring:** each criterion gets a score from 1 to 4 against its anchors, or "not assessed".
- **Evidence:** every score needs at least one verified exact quote with its turn number.
- **Confidence:** two runs at temperature 0. If they differ by more than 1 point, the score is marked low confidence.
- **Weighted score:** Σ(w·s) ÷ Σw over the assessed criteria, shown as "k of n assessed". There is no hire or no-hire verdict.
- **Integrity flags** are listed separately and never change a score.
- **Resume:** one tailored question plus a claim check. Identity details are stripped before scoring.

## 4. Non-functional requirements
| Area | Requirement |
|---|---|
| Latency | Measured per turn, from the end of the candidate's speech to the first audio of the real question: p50 ≤ 1.2 s, p95 ≤ 2 s. A turn over 2000 ms counts as over budget |
| Barge-in | Speech stops in under 300 ms |
| Privacy | Video and audio are never recorded. Keys live only in the vault or the VPS env |
| Reliability | State is checkpointed before every utterance. A failed checkpoint is logged and the interview continues |
| Accessibility | Keyboard operable; works in mobile browsers |
| Language | English (en-IN). Hindi is a stretch goal |

## 5. Stack (each item has a stated purpose, see DESIGN §5)
- **Web:** Next.js. **API:** FastAPI.
- **Agent:** a LiveKit Agents (Python) worker on a self-hosted LiveKit server.
- **Speech:** Gnani STT/TTS through `livekit-plugins-gnani` only, with no fallback vendor.
- **LLM:** Mistral (mistral-small for live decisions, mistral-large for evaluation).
- **Database:** PostgreSQL 16 running natively (no pgvector, no Docker).

## 6. Metrics
- **Per turn:** eou, stt, llm_ttft, tts_ttfb, e2e, speech_ms, words, stt_confidence.
- **Per interview:** e2e p50 and p95, turns over budget, talk ratio, dead air, interruptions, reconnects, strikes, questions asked ÷ planned, criteria covered, probes per question, average answer words, wpm, and active time used ÷ planned.

## 7. Out of scope
Face or eye tracking, recording, AI feedback to candidates, multi-recruiter accounts, any vendor fallback, and hosting (decided at submission). Scaling to 10k concurrent interviews is a design note only.

## 8. Cut line if late (in this order)
r4 ops page polish → resume claim check → Hindi → recruiter role suggestions.
**Never cut:** consent gate, strikes, barge-in, evidence-verified scores.

## 9. Open items for the owner
1. Sign off this PRD.
2. Confirm the assumptions: the `prompt` agent attribute for the question card; no `q_total`; an integrity end is stored as status completed with end_reason `ended_integrity`; no store retry or backoff; no Silero VAD unless barge-in misses 300 ms.
