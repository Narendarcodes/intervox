# Intervox

AI voice interviewer: recruiters define a role and criteria, share a link, and review evidence-backed evaluations of live AI voice interviews. Built for the Gnani.ai Full-Stack + AI Engineer assignment.

- Spec: [DESIGN.md](DESIGN.md) · Agent rules: [AGENTS.md](AGENTS.md) · Tasks: [tasks.json](tasks.json)
- Diagrams: [docs/architecture.svg](docs/architecture.svg) · Wireframes: [candidate](docs/wireframes-candidate.svg), [recruiter](docs/wireframes-recruiter.svg)

Stack: Next.js 15 · FastAPI · PostgreSQL · LiveKit Agents · Gnani STT/TTS · LLM

## Run locally
`make install`, then `make dev` (web :3000, API :8000) and `make check` (ruff, pytest, tsc, eslint). Copy `.env.example` to `.env`. Migrations: `cd services/api && uv run alembic upgrade head` (needs DATABASE_URL). Local DB: native PostgreSQL 16 on the VPS, port 55432 (no Docker).

## Deploy
Everything runs natively on the VPS for now (no Docker). Hosting is decided at the end: Azure for Students (VM + Flexible PostgreSQL) or Render/Railway, whose config is written then. Secrets live only in the host env, never in git.

## Decisions
Recorded here as they are made (provider fallbacks, scope cuts, trade-offs).

Status: spec v1, implementation starting (iv-1).
- 2026-12-19: No Docker. Compose file, app Dockerfiles and render.yaml removed: the Render credit isn't available and containers added disk and no purpose on one VPS. PostgreSQL 16 and LiveKit server run natively.
- 2026-12-18: Astryx deferred. The npm package `astryx` is an empty 0.0.0 placeholder, so the web skeleton ships without it; UI kit to be decided before iv-6/iv-8.
