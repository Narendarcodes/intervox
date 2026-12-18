# Intervox decisions (locked 18 Dec 2026, owner grilling, 6 rounds)

These supersede DESIGN.md wherever they differ; later rounds supersede earlier lines (including PR #4 "Part III", which is a proposal only). DESIGN v3 must be rewritten from this file.

## Product
- Priority: natural voice conversation first (latency, barge-in, follow-ups); evaluation quality second.
- Interviewer on screen: pre-rendered state clips (Idle, Greeting, Speaking, Listening, Thinking, Interrupted, Paused, Goodbye) switched by `agent_state`. Character = handmade felt puppet (design/vox.jpg), mostly still with nod/blinks while speaking, no lip-sync.
- Live screen is a video call: interviewer tile large, candidate self-view small bottom-right, one caption line (interviewer words only, toggleable), control bar: camera status, repeat question, end. **No Mute button. No transcript on candidate view** (transcript is recruiter-only).
- Questions: LLM suggests from JD, recruiter edits and locks. Follow-ups dynamic. Criteria: LLM suggests 3–5 with weights and 1–4 level anchors, recruiter edits and locks.
- Interview shape per role, default 5 questions / 15 min; demo role 5 min.
- Resume: one tailored question + claim check; identity stripped before scoring.
- Language: English (en-IN) for the build; Hindi is a stretch.
- Recruiter auth: one shared passcode. Candidate gets no AI feedback; recruiter decides and emails.
- Recruiter MVP: interviews list, create role, scorecard + decision, ops page.

## Camera, mic, tab rules (strikes)
- Interview blocked if camera or mic not allowed. Device check confirms both tracks live before Start.
- MVP strike triggers ONLY: tab switch (page hidden via visibilitychange, not window blur), mic track lost/permission revoked, camera track lost/permission revoked. No face detection, no multiple-face, no eye tracking in MVP (later if time).
- Every incident costs a chance. On incident: interviewer stops, clock pauses, overlay shows countdown (10 s), reason, "Chance n of 3". Fixed in time: current question repeats. Third incident, or not fixed in 10 s: interview ends as "Ended: integrity"; answers so far are still evaluated; recruiter sees strike timeline.
- Network drop is NOT a strike: separate reconnect flow, 10-min rejoin window.
- Rules shown on the consent page and agreed to. Client-side detection accepted for MVP; server also checks both tracks are published.
- Video/audio never recorded.

## Voice pipeline
- LiveKit self-hosted locally on the VPS (TCP mode for dev), LiveKit Agents (Python) worker.
- STT/TTS: Gnani via official `livekit-plugins-gnani` (needs livekit-agents >= 1.9.1). No custom adapters, no fallback vendor.
  - STT prisma-v3.0, `en-IN`, keyterms from the JD. Gnani VAD min silence ~600 ms; LiveKit semantic turn detector decides end of turn; merge segments into one answer; send `commit` on our end-of-turn. Fresh STT session per question (avoids Gnani's 15-min session cap and 60 s idle timeout).
  - TTS timbre-v3.0; voice chosen by ear from 3 samples once the key arrives. One request at a time per WS connection; no cancel message, so barge-in stops playback locally.
- LLM: Mistral API. mistral-small for live `decide()`, mistral-large for evaluation.
- While deciding: pre-generated short spoken acknowledgements (rotated), Thinking clip.
- Probes only when answer shallow or a target criterion uncovered; max 2 per question; none once the question is over its time budget.
- Latency target end-to-end (end of candidate speech → first agent audio): p50 ≤ 1.2 s, p95 ≤ 2 s.

## Data and metrics
- Postgres only (native PostgreSQL 16 on the VPS, port 55432; no Docker, round 9). **No pgvector** in MVP (transcript fits in context; similar-answer detection is a scale note).
- Per turn (`turn_metrics`): eou_ms, stt_ms, llm_ttft_ms, tts_ttfb_ms, e2e_ms = eou + llm_ttft + tts_ttfb, speech_ms, words, stt_confidence.
- Per interview (`interview_metrics`, computed at completion): e2e p50/p95, turns over budget, talk ratio (candidate speech ÷ all speech), dead air (gaps > 3 s: count, ms), interruptions, reconnects, strikes, questions asked ÷ planned, criteria covered, probes per question, avg answer words, wpm, time used ÷ planned.
- Evaluation: anchored 1–4 per criterion or "not assessed"; each score needs ≥ 1 verified exact quote with turn number; two runs at temperature 0, > 1 point apart → low confidence; weighted score = Σ(w·s) ÷ Σw over assessed criteria, shown as "k of n assessed"; no hire/no-hire verdict; integrity flags listed separately, never change scores.

## Round 7 (18 Dec 2026, engine spec)
- A different incident during the 10 s hold costs another chance; the same kind repeating counts once.
- Turns over budget = e2e_ms > 2000 (the p95 target).
- Time used ÷ planned = active time only (network pauses and strike holds excluded).
- Candidate presses End: status completed, reason ended_by_candidate, still evaluated; recruiter sees "Ended early".
- After a strike or drop mid-answer, the question repeats and the earlier partial answer is kept (decide and eval see both parts as one answer).
- AGENTS.md: no SpeechProvider; Gnani only via livekit-plugins-gnani.

## Round 8 (19 Dec 2026, visual design; supersedes the felt-puppet clips above)
- **No pre-rendered or still interviewer clips and no felt character.** Vox is a voice tile: monogram + live waveform driven by agent audio, state chip from `agent_state`.
- Layout follows micro1's Zara interview, in Intervox's own brand; Apple-like restraint (DESIGN Part IV).
- Palette: forest green `#123D33` on neutral `#F3F4F1`, mint tints for "current", alert red only for problems. No orange, no orbs or gradient blobs, no green status dots.
- Fonts: Satoshi (headings, brand), Geist Sans (UI), Geist Mono (numbers).
- Captions panel shows Vox's lines only, time-stamped; still no candidate transcript on the candidate view.
- Recruiter UI reference: Dribbble 11398840 (Josh Nelson); built with the same tokens, no stock UI kit.
- Approved prototype: `design/v3/live.html`.

## Round 9 (19 Dec 2026, infrastructure)
- **No Docker** for intervox: no compose file, no app Dockerfiles, no render.yaml. PostgreSQL 16 and LiveKit server run natively on the VPS; CI keeps GitHub's postgres service.
- The Render $50 credit is not available. Hosting is decided at submission: Azure for Students (VM + Flexible PostgreSQL) or Render/Railway, with its config written then.
- Every tool in the stack must state its purpose (DESIGN §5); no speculative infrastructure.

## Way of working
- Everything runs on the VPS for now; deployment (Vercel/Render/Neon/LiveKit Cloud) decided later.
- Dev access: SSH tunnel to the VPS (localhost = secure context for camera/mic).
- Spec first (`specs/iv-N-*.md`: goal, interface, done_when, tests), then tests, then code. One task = one branch = one PR; CI green before merge; `tasks.json.passes` flips only when done_when is proven.
- Fake-candidate harness: scripted answers through fake STT/TTS so CI runs a whole interview (questions, probes, strikes, reconnect, end, eval).
- Build MVP first, add features after.

## Next steps (in order)
1. Rewrite DESIGN.md Part III (branch `iv-design-3`, PR #4) from this file; update docs/STRUCTURE.md (remove `speech/` adapters, pgvector, Mute; add strikes).
2. Write `specs/iv-5-engine.md`: pure engine (states, time budgets, probe/next/close, strikes, checkpoint shape) + metrics math, with tests. Owner reviews before code.
3. Then: iv-2b migration 0002 (turn_metrics columns, interview_metrics, evaluations columns, session_events kinds incl. strike kinds), iv-6 invite/consent/device check/strikes, iv-4 voice loop (needs Gnani + Mistral keys), iv-7 eval, iv-8 recruiter UI, iv-9 architecture page, iv-10 demo.
- Deadline: submit Sun 20 Dec 2026 20:00 IST.
