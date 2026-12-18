# Intervox

AI voice interviewer: recruiters define a role and criteria, share a link, and review evidence-backed evaluations of live AI voice interviews. Built for the Gnani.ai Full-Stack + AI Engineer assignment.

- Spec: [DESIGN.md](DESIGN.md) · Agent rules: [AGENTS.md](AGENTS.md) · Tasks: [tasks.json](tasks.json)
- Diagrams: [docs/architecture.svg](docs/architecture.svg) · Wireframes: [candidate](docs/wireframes-candidate.svg), [recruiter](docs/wireframes-recruiter.svg)

Stack: Next.js 15 · FastAPI · PostgreSQL · LiveKit Agents · Gnani STT/TTS · LLM

## Decisions
Recorded here as they are made (provider fallbacks, scope cuts, trade-offs).

Status: spec v1, implementation starting (iv-1).
