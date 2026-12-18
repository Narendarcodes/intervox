# Repository structure

`=` exists on main today, `+` planned (DESIGN Part III, from `docs/DECISIONS.md`).

```
intervox/
├── = AGENTS.md                      Rules for coding agents: lean execution, scope, report format
├── = CLAUDE.md                      Points Claude Code at AGENTS.md
├── = DESIGN.md                      Product + architecture design (Parts I–III; Part III wins)
├── = README.md                      Setup, run, deploy, decisions log
├── = tasks.json                     Task list iv-1…iv-10 with done_when and passes
├── = Makefile                       make dev / test / lint / migrate across all services
├── = docker-compose.yml             Local Postgres 16 for dev (no pgvector)
├── = render.yaml                    Render blueprint: API + agent services (deploy decided later)
├── = .env.example                   Every env var, no secrets
├── = .github/workflows/ci.yml       Lint + tests for web, api, agent; migration test on PG16
├── = .claude/skills/karpathy-guidelines/SKILL.md   Coding-style skill for agents
│
├── + specs/                         One spec per task, written before code
│   ├── + iv-5-engine.md             Engine + metrics math: goal, interface, done_when, tests
│   └── + iv-N-*.md                  …one file per remaining task
│
├── = docs/
│   ├── = DECISIONS.md               Locked owner decisions (source of truth)
│   ├── + AGENT.md                   Interviewer agent design: wiring, turn loop, prompts, latency, failures
│   ├── = architecture.svg
│   ├── = wireframes-candidate.svg
│   ├── = wireframes-recruiter.svg
│   └── + STRUCTURE.md               This file
├── = design/                        v3 = current screens (live.html approved), v2 = archived; published on gh-pages
│
├── apps/
│   └── web/                         Next.js 15 frontend
│       ├── = package.json, next.config.ts, tsconfig.json, eslint.config.mjs
│       ├── app/
│       │   ├── = layout.tsx         Root layout, fonts (Satoshi, Geist Sans/Mono)
│       │   ├── + tokens.css         Design tokens (DESIGN Part IV §39); only place for colours
│       │   ├── = page.tsx           Landing → recruiter list
│       │   ├── + (recruiter)/
│       │   │   ├── + interviews/page.tsx          Interview list with status + filters
│       │   │   ├── + roles/new/page.tsx           Create role: JD → suggested questions + criteria, edit, lock
│       │   │   ├── + interviews/[id]/page.tsx     Scorecard: scores, evidence, transcript, strike timeline, decision
│       │   │   └── + ops/[id]/page.tsx            Latency + conversation metrics, session events
│       │   ├── + i/[token]/
│       │   │   ├── + page.tsx                     Invite: AI disclosure, rules (strikes), consent, resume upload
│       │   │   ├── + check/page.tsx               Mic + camera check; Start only when both tracks are live
│       │   │   ├── + live/page.tsx                Video-call interview
│       │   │   └── + done/page.tsx                Completion + what happens next (no AI feedback)
│       │   └── + architecture/page.tsx            Diagrams + 10k-scale design
│       ├── components/
│       │   ├── + live/
│       │   │   ├── + VoiceTile.tsx                Vox monogram + live waveform + state chip from agent_state
│       │   │   ├── + SelfView.tsx                 Candidate camera, mirrored, corner tile
│       │   │   ├── + QuestionCard.tsx             Question n of N, text, per-question time track
│       │   │   ├── + CaptionsPanel.tsx            Vox-only time-stamped captions, toggleable
│       │   │   ├── + ControlBar.tsx               Camera status, repeat question, end (no Mute)
│       │   │   ├── + InterviewTimer.tsx           Question x of n + elapsed / budget
│       │   │   ├── + StrikeOverlay.tsx            10 s countdown, reason, "Chance n of 3"
│       │   │   └── + ReconnectOverlay.tsx         Network drop: paused, auto-retry, 10-min rejoin
│       │   ├── + scorecard/
│       │   │   ├── + CriterionCard.tsx            Score 1–4 or not assessed, confidence
│       │   │   ├── + EvidenceQuote.tsx            Verified quote linked to turn T14
│       │   │   ├── + Transcript.tsx               Numbered turns, jump-to-turn (recruiter only)
│       │   │   ├── + StrikeTimeline.tsx           Integrity incidents; never affect scores
│       │   │   └── + DecisionBar.tsx              Advance / hold / reject + note
│       │   └── + ui/                              Button, Tag, Input, Card, Table (one design system)
│       ├── lib/
│       │   ├── + api.ts                           Typed client generated from FastAPI OpenAPI
│       │   ├── + livekit.ts                       Room connect, publish mic + camera, read attributes
│       │   └── + strikes.ts                       visibilitychange + track ended/muted watchers → incident events
│
├── services/
│   ├── api/                         FastAPI backend
│   │   ├── = pyproject.toml, uv.lock, Dockerfile, alembic.ini
│   │   ├── alembic/
│   │   │   ├── = env.py
│   │   │   └── versions/
│   │   │       ├── = 0001_initial_schema_design_8.py   7 core tables
│   │   │       └── + 0002_metrics_strikes.py            interview_metrics, turn/eval columns, strike event kinds
│   │   ├── app/
│   │   │   ├── = main.py            App factory, CORS, /healthz
│   │   │   ├── = db.py              Engine + session
│   │   │   ├── = models/tables.py   SQLAlchemy models
│   │   │   ├── + schemas/           Pydantic request/response + criteria, decision, eval schemas
│   │   │   ├── + routes/
│   │   │   │   ├── + roles.py       Create role (suggest + lock questions/criteria), list interviews
│   │   │   │   ├── + invites.py     Create invite, public metadata, consent, join → LiveKit token
│   │   │   │   ├── + interviews.py  Transcript, state, evaluation, decision
│   │   │   │   └── + metrics.py     Per-turn + per-interview metrics for ops page
│   │   │   ├── + eval/
│   │   │   │   ├── + worker.py      Polls eval_jobs, retries, marks failed
│   │   │   │   ├── + score.py       mistral-large, two runs at temp 0, 1–4 per criterion, consistency
│   │   │   │   ├── + verify.py      verify_quotes: exact-substring check per turn
│   │   │   │   └── + metrics.py     Writes interview_metrics using agent/metrics_math formulas
│   │   │   ├── + livekit.py         Token minting + agent dispatch
│   │   │   └── + security.py        Recruiter passcode, invite tokens, blind eval input
│   │   └── tests/
│   │       ├── = test_health.py
│   │       ├── = test_migrations.py Upgrade/downgrade on real PG16
│   │       └── + test_consent_gate.py, test_verify_quotes.py, test_metrics.py, test_eval_injection.py
│   │
│   └── agent/                       LiveKit Agents worker (VPS)
│       ├── = pyproject.toml, uv.lock, Dockerfile   (+ livekit-agents >= 1.9.1, livekit-plugins-gnani)
│       ├── agent/
│       │   ├── = main.py            Entrypoint: join room, AgentSession with Gnani STT/TTS + turn detector
│       │   ├── + engine.py          Pure state machine: step(state, event, now_ms) → (state, actions)
│       │   ├── + metrics_math.py    Pure formulas: percentiles, talk ratio, dead air, weighted score…
│       │   ├── + planner.py         decide(): mistral-small → probe / next / close JSON
│       │   ├── + llm.py             Mistral client, timeouts, retries
│       │   ├── + store.py           Checkpoint state, append turns + events, enqueue eval
│       │   ├── + metrics.py         Collects per-turn timings → turn_metrics
│       │   ├── + strikes.py         Browser incidents (data channel) + server track checks → engine events
│       │   ├── + state_pub.py       Publishes agent_state + q_index as participant attributes
│       │   └── + prompts.py         Interviewer + planner prompts, injection guard
│       └── tests/
│           ├── = test_import.py
│           ├── + harness.py         Fake-candidate harness: scripted answers, fake STT/TTS/LLM, fake clock
│           └── + test_engine.py, test_metrics_math.py, test_strikes.py, test_resume.py, test_barge_in.py
│
└── packages/
    └── + shared/                    JSON Schemas shared by api + agent (criteria, decide, eval)
```

Why this split: `engine.py`, `metrics_math.py` and `eval/verify.py` are pure functions, so the core logic is tested without audio, keys or a database. Gnani comes in only through the official `livekit-plugins-gnani` inside `main.py`; there are no custom speech adapters. The API owns everything after the call (eval, metrics); the agent owns only the live conversation.

Removed vs the first draft of this file: `agent/speech/` adapters and `SpeechProvider`, `eval/embed.py` + pgvector (`answer_embeddings`), `lib/presence.ts` (MediaPipe face detection), the Mute control.
