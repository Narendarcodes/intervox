# Repository structure

`=` exists on main today, `+` planned (DESIGN Part III).

```
intervox/
├── = AGENTS.md                      Rules for coding agents: lean execution, scope, report format
├── = CLAUDE.md                      Points Claude Code at AGENTS.md
├── = DESIGN.md                      Product + architecture design (Parts I–III)
├── = README.md                      Setup, run, deploy, decisions log
├── = tasks.json                     Task list iv-1…iv-10 with done_when and passes
├── = Makefile                       make dev / test / lint / migrate across all services
├── = docker-compose.yml             Local Postgres (+ pgvector) for dev
├── = render.yaml                    Render blueprint: API + agent services
├── = .env.example                   Every env var, no secrets
├── = .github/workflows/ci.yml       Lint + tests for web, api, agent; migration test on PG16
├── = .claude/skills/karpathy-guidelines/SKILL.md   Coding-style skill for agents
│
├── + specs/                         One spec per task, written before code
│   ├── + iv-5-engine.md             Goal, interface, done_when, tests for the engine
│   └── + iv-N-*.md                  …one file per remaining task
│
├── = docs/                          Diagrams and wireframes (SVG)
│   ├── = architecture.svg
│   ├── = wireframes-candidate.svg
│   ├── = wireframes-recruiter.svg
│   └── + STRUCTURE.md               This file
├── = design/                        Hi-fi HTML screens + diagrams (published on gh-pages, Figma import)
│
├── apps/
│   └── web/                         Next.js 15 frontend (Vercel)
│       ├── = package.json, next.config.ts, tsconfig.json, eslint.config.mjs
│       ├── app/
│       │   ├── = layout.tsx         Root layout, fonts (IBM Plex Sans/Mono), tokens
│       │   ├── = page.tsx           Landing → recruiter list
│       │   ├── + (recruiter)/
│       │   │   ├── + interviews/page.tsx          Interview list with status + filters
│       │   │   ├── + roles/new/page.tsx           Create role: JD, criteria + weights, questions
│       │   │   ├── + interviews/[id]/page.tsx     Scorecard: scores, evidence, transcript, decision
│       │   │   └── + ops/[id]/page.tsx            Latency + conversation metrics, session events
│       │   ├── + i/[token]/
│       │   │   ├── + page.tsx                     Invite: disclosure, consent, resume upload
│       │   │   ├── + check/page.tsx               Mic + camera check with previews
│       │   │   ├── + live/page.tsx                Video-call interview
│       │   │   └── + done/page.tsx                Completion + what happens next
│       │   └── + architecture/page.tsx            Diagrams + 10k-scale design
│       ├── components/
│       │   ├── + live/
│       │   │   ├── + VideoStage.tsx               Interviewer tile; plays state clip from agent_state
│       │   │   ├── + SelfView.tsx                 Candidate camera, mirrored, corner tile
│       │   │   ├── + Captions.tsx                 One live caption line, toggleable
│       │   │   ├── + ControlBar.tsx               Mic, camera, repeat question, end
│       │   │   ├── + InterviewTimer.tsx           Question x of n + elapsed / budget
│       │   │   └── + ReconnectOverlay.tsx         Paused state, auto-retry, rejoin
│       │   ├── + scorecard/
│       │   │   ├── + CriterionCard.tsx            Score 1–4 or not assessed, confidence
│       │   │   ├── + EvidenceQuote.tsx            Verified quote linked to turn T14
│       │   │   ├── + Transcript.tsx               Numbered turns, jump-to-turn
│       │   │   └── + DecisionBar.tsx              Advance / hold / reject + note
│       │   └── + ui/                              Button, Tag, Input, Card, Table (one design system)
│       ├── lib/
│       │   ├── + api.ts                           Typed client generated from FastAPI OpenAPI
│       │   ├── + livekit.ts                       Room connect, publish mic + camera, read attributes
│       │   └── + presence.ts                      MediaPipe face detection 1 fps → presence events
│       └── public/clips/ +                        8 interviewer state clips (mp4/webm) + poster frames
│
├── services/
│   ├── api/                         FastAPI backend (Render)
│   │   ├── = pyproject.toml, uv.lock, Dockerfile, alembic.ini
│   │   ├── alembic/
│   │   │   ├── = env.py
│   │   │   └── versions/
│   │   │       ├── = 0001_initial_schema_design_8.py   7 core tables
│   │   │       └── + 0002_metrics_pgvector.py          interview_metrics, answer_embeddings, columns
│   │   ├── app/
│   │   │   ├── = main.py            App factory, CORS, /healthz
│   │   │   ├── = db.py              Engine + session
│   │   │   ├── = models/tables.py   SQLAlchemy models
│   │   │   ├── + schemas/           Pydantic request/response + criteria, decision, eval schemas
│   │   │   ├── + routes/
│   │   │   │   ├── + roles.py       Create role, list interviews
│   │   │   │   ├── + invites.py     Create invite, public metadata, consent, join → LiveKit token
│   │   │   │   ├── + interviews.py  Transcript, state, evaluation, decision
│   │   │   │   └── + metrics.py     Per-turn + per-interview metrics for ops page
│   │   │   ├── + eval/
│   │   │   │   ├── + worker.py      Polls eval_jobs, retries, marks failed
│   │   │   │   ├── + embed.py       mistral-embed → answer_embeddings, similar-answer flags
│   │   │   │   ├── + score.py       Two eval runs, 1–4 per criterion, consistency
│   │   │   │   ├── + verify.py      verify_quotes: exact-substring check per turn
│   │   │   │   └── + metrics.py     Computes interview_metrics (formulas in DESIGN §32)
│   │   │   ├── + livekit.py         Token minting + agent dispatch
│   │   │   └── + security.py        Recruiter passcode, invite tokens, blind eval input
│   │   └── tests/
│   │       ├── = test_health.py
│   │       ├── = test_migrations.py Upgrade/downgrade on real PG16
│   │       └── + test_consent_gate.py, test_verify_quotes.py, test_metrics.py, test_eval_injection.py
│   │
│   └── agent/                       LiveKit Agents worker (Render / VPS)
│       ├── = pyproject.toml, uv.lock, Dockerfile
│       ├── agent/
│       │   ├── = main.py            Entrypoint: join room, build session, wire modules
│       │   ├── + engine.py          Pure state machine: (event, state) → (state, actions)
│       │   ├── + metrics_math.py    Pure formulas: percentiles, talk ratio, dead air…
│       │   ├── + planner.py         decide(): Mistral small → probe / next / close JSON
│       │   ├── + llm.py             Mistral chat + embed, timeouts, retries
│       │   ├── + speech/
│       │   │   ├── + base.py        SpeechProvider interface (swap vendors)
│       │   │   ├── + gnani_stt.py   Streaming STT adapter
│       │   │   └── + gnani_tts.py   Streaming TTS adapter
│       │   ├── + store.py           Checkpoint state, append turns, enqueue eval
│       │   ├── + metrics.py         Collects per-turn timings → turn_metrics
│       │   ├── + presence.py        Browser presence events (data channel) → session_events
│       │   ├── + state_pub.py       Publishes agent_state + q_index as room attributes
│       │   └── + prompts.py         Interviewer + planner prompts, injection guard
│       └── tests/
│           ├── = test_import.py
│           └── + test_engine.py, test_metrics_math.py, test_resume.py, test_barge_in.py
│
└── packages/
    └── + shared/                    JSON Schemas shared by api + agent (criteria, decide, eval)
```

Why this split: `engine.py`, `metrics_math.py` and `eval/verify.py` are pure functions, so the core logic is tested without audio, keys or a database. Vendors sit behind `speech/base.py` and `llm.py`, so Gnani or Mistral can be swapped without touching the engine. The API owns everything after the call (eval, metrics); the agent owns only the live conversation.
