# Intervox

AI voice interviewer: recruiters define a role and criteria, share a link, and review evidence-backed evaluations of live AI voice interviews. Built for the Gnani.ai Full-Stack + AI Engineer assignment.

- Spec: [DESIGN.md](DESIGN.md) · Agent rules: [AGENTS.md](AGENTS.md) · Tasks: [tasks.json](tasks.json)
- Diagrams: [docs/architecture.svg](docs/architecture.svg) · Wireframes: [candidate](docs/wireframes-candidate.svg), [recruiter](docs/wireframes-recruiter.svg)

Stack: Next.js 15 · FastAPI · PostgreSQL · LiveKit Agents · Gnani STT/TTS · LLM

## Run locally
`make install`, then `make dev` (web :3000, API :8000) and `make check` (ruff, pytest, tsc, eslint). Copy `.env.example` to `.env`. Migrations: `cd services/api && uv run alembic upgrade head` (needs DATABASE_URL; `docker compose up db` for local).

## Deploy
Web: Vercel, root `apps/web`. API + agent: Render Blueprint `render.yaml` (Docker; API runs `alembic upgrade head` before deploy). Secrets are set in each dashboard, never committed.

## Decisions
Recorded here as they are made (provider fallbacks, scope cuts, trade-offs).

Status: spec v1, implementation starting (iv-1).
- 2026-12-19: Visual design v3 locked (DESIGN Part IV): forest palette, Satoshi + Geist, Vox voice tile; no stock UI kit, no interviewer clips.
- 2026-12-18: Astryx deferred. The npm package `astryx` is an empty 0.0.0 placeholder, so the web skeleton ships without it; UI kit to be decided before iv-6/iv-8.
