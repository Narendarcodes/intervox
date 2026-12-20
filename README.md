# Intervox

AI voice interviewer: recruiters define a role and criteria, share a link, and review evidence-backed evaluations of live AI voice interviews. Built for the Gnani.ai Full-Stack + AI Engineer assignment.

- Spec: [DESIGN.md](DESIGN.md) · Agent rules: [AGENTS.md](AGENTS.md) · Tasks: [tasks.json](tasks.json)
- Diagrams: [docs/architecture.svg](docs/architecture.svg) · Wireframes: [candidate](docs/wireframes-candidate.svg), [recruiter](docs/wireframes-recruiter.svg)
- Demo recording script: [DEMO.md](DEMO.md) · Local dev details: [docs/LOCAL-DEV.md](docs/LOCAL-DEV.md)

Stack: Next.js 15 · FastAPI · PostgreSQL · LiveKit Agents · Gnani STT/TTS · LLM

## What it is

A recruiter creates a role (title, JD, 3–5 weighted criteria, questions, duration) and shares an invite link. The candidate opens the link, sees the AI disclosure, consents, passes a camera + mic check, and interviews live with Vox, an AI voice agent. Afterwards an eval worker scores the transcript against the criteria — every score backed by exact quotes from the transcript — and the recruiter records the human decision (advance / hold / reject). Integrity events (tab hidden, mic/camera lost, interruptions, reconnects) are listed separately on the scorecard and never change a score.

## Quickstart (run locally)

Needs Docker, Python ≥ 3.12, Node 18.18+ and `uv`. If `pnpm` is missing, run `corepack enable` once (the repo pins `pnpm@12.15.0` via `packageManager`).

1. `make install` (or `uv sync` in `services/api` and `services/agent`, `pnpm install` in `apps/web`).
2. Copy `.env.example` to `.env`. Fill in `GNANI_API_KEY`, `LLM_API_KEY` and the model names, and set `RECRUITER_PASSCODE_HASH` — [docs/LOCAL-DEV.md](docs/LOCAL-DEV.md) has the recipe; the dev passcode is `testpass`.
3. `docker compose up -d db livekit` (Postgres on :5432, self-hosted LiveKit on :7880).
4. Migrate: `cd services/api && uv run alembic upgrade head`.
5. Start the stack:
   - Windows: `.\scripts\dev-local.ps1 up` — starts db + LiveKit (idempotent, it runs the compose step itself), then API :8000, eval worker, agent and web :3000 natively. Logs in `.dev-logs/`; `status` and `down` inspect/stop.
   - Linux: `make dev` (web :3000 + API :8000 only). A live interview also needs the agent and the eval worker: `make dev-agent` and `cd services/api && uv run python -m app.eval.poll`.
6. Recruiter sign-in: http://localhost:3000/recruiter/sign-in with the dev passcode (`testpass`).

Seed a demo role (5 criteria, 3 questions, 5 min) and one invite without clicking through the UI:

```powershell
$env:DEV_PASSCODE="testpass"
services/api/.venv/Scripts/python.exe scripts/seed-demo.py   # any python with httpx works
```

It prints the candidate link and the recruiter URLs. [DEMO.md](DEMO.md) is the timed recording script that uses them. (The role builder's length dropdown starts at 10 min; the 5-minute demo role is created through the API, which accepts 300–3600 s.)

## Tests

`make check` runs the full local gate: ruff + pytest for the API and the agent (with coverage floors on the agent's engine/metrics modules), `tsc` + eslint + unit/e2e for the web, and a gitleaks secret scan over git history. CI (`.github/workflows/ci.yml`) runs a similar set on every push: web lint/typecheck/build, ruff + pytest for both Python services, and the gitleaks scan. Notes:

- `pnpm` commands may need `corepack enable` first.
- The `secrets` target needs [gitleaks](https://github.com/gitleaks/gitleaks) installed; without it, run `make lint typecheck test`.
- Individual targets: `make lint`, `make typecheck`, `make test`.

## Architecture

- [DESIGN.md](DESIGN.md) is the source of truth: data model (§8), API (§9), interview engine state machine (§7, §22), evaluation with quote verification (§10), latency budget (§11), the 10k-concurrent design (§13) and the sequence diagrams (§19–21). [docs/architecture.svg](docs/architecture.svg) is the system diagram.
- In one paragraph: recruiter creates a role + invite link `/i/:token` → candidate consent (stored server-side; `join` returns 409 without it) → device check → LiveKit token + agent dispatch → the agent runs the interview state machine and checkpoints to Postgres after every turn → on completion an eval job is queued; the eval worker produces the scorecard and the ops metrics.
- In-app: `/architecture` (`apps/web/app/architecture`, spec iv-9) renders the system diagram, engine state machine, data model, latency budget, strike rules and the 10k design, tagging every number as design target, in-code constant, or measured. It is new at the time of writing (uncommitted); until a demo run is recorded, its latency figures are design targets, not measurements (AC-9.2 stays open until then).

## Deploy

Web: Vercel, root `apps/web`. API + agent: Render Blueprint `render.yaml` (Docker; API runs `alembic upgrade head` before deploy). Secrets are set in each dashboard, never committed.

## Known limits

What this build honestly does not do:

- **Browser-level tampering with strike reporting is not checked.** Tab-hidden / mic-lost / camera-lost strikes are reported by the candidate's own browser over a LiveKit data message; a candidate can block or forge that message (spec iv-6 lists this as "not checked"). Strikes are shown separately on the scorecard and never change a score, but they are a signal, not proof.
- **Single-region deployment.** Web (Vercel), API + agent (Render) and Postgres each run in one region; no cross-region failover is configured.
- **The eval uses two LLM scoring runs per interview** (temperature 0) and flags any criterion where the two runs differ by more than 1 point as low confidence. That is a deliberate consistency check, but it doubles eval cost and adds seconds before the scorecard is ready.
- **Gnani free-credit limits.** STT/TTS is Gnani only, on the key in `.env`; a free-credit account can run out mid-demo, and no fallback speech provider is wired up (the brief allows one).
- **The 10k-concurrent design is documented, not built** (DESIGN.md §13). Today it is one API, one agent worker and a Postgres job table. The scaling seams (`InterviewStore`, `JobQueue`, `SpeechProvider`) exist as small interfaces, but nothing beyond a single-region deploy has been built or load-tested.

## Decisions

Recorded here as they are made (provider fallbacks, scope cuts, trade-offs).

Status: spec v1; implementation in progress — per-task state in [tasks.json](tasks.json).
- 2026-12-18: Astryx deferred. The npm package `astryx` is an empty 0.0.0 placeholder, so the web skeleton ships without it; UI kit to be decided before iv-6/iv-8.
