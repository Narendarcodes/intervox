# Specs index

One spec per task, written and approved before tests and code (docs/PLAN.md). Status: draft = awaiting owner review.

| Task | Tier | Spec | What it covers | Depends on | Status |
|---|---|---|---|---|---|
| iv-ci | C3 | iv-ci-gate.md | CI gate, secret scan, coverage | none | draft |
| iv-5 | C3 | iv-5-engine.md | Pure interview engine: phases, time budgets, probe/next/close, strikes, pause/resume, checkpoint; metrics math; fake-candidate harness | none | draft, round-7 answers in |
| iv-2b | C3 | iv-2b-migration-0002.md | Migration 0002: turn/interview metrics, strike event kinds, evaluation columns | iv-2 (done) | draft |
| iv-6 | C3 | iv-6-invite-consent-strikes.md | Invite link, consent gate (409), resume, camera + mic check, browser strike detection | iv-2b | draft |
| iv-4 | C3 | iv-4-voice-loop.md | LiveKit agent: Gnani STT/TTS plugin, Mistral decide, engine runner, checkpoints, turn metrics | iv-5, iv-2b, keys | draft |
| iv-7 | C3 | iv-7-evaluation.md | Eval worker: 1–4 scores, verified quotes, two-run consistency, interview_metrics | iv-4 | draft |
| iv-8 | C3 | iv-8-recruiter-ui.md | Recruiter: list, create role, scorecard + decision, ops | iv-7, r1–r4 designs | draft |
| iv-9 | C1 | iv-9-architecture-page.md | /architecture page + README | none | draft |
| iv-10 | C0 | iv-10-demo-submit.md | Rehearsal, 3–5 min recording, submission by Sun 20 Dec 20:00 IST | all | draft |

Kernel rules, tier table and the gaps fixed: `KERNEL.md`. ADRs: `docs/adr/`.
