# iv-9: Architecture page and README

Status: draft for owner review (Coding Kernel revision, 19 Dec 2026). Depends on: none (content from DESIGN, AGENT.md).

## Goal
`/architecture` explains the system to a reviewer in five minutes: system diagram, agent diagram, data model, latency budget with measured numbers, strike rules, and the 10k-concurrent design (not built). README covers setup, run, tests and decisions.

## Interface
`apps/web/app/architecture/page.tsx` (static, design tokens), SVGs from `docs/`. README sections: what it is, demo link, run locally, tests, architecture, decisions, limits.

## done_when
Page renders all diagrams and the 10k section; README steps work from a clean clone on the VPS; measured p50/p95 from the demo interview shown.

## Tests
Build passes; link checker on README and page; visual snapshot.

## Kernel
- **Tier (preflight): C1.** One static page and README; no behaviour change elsewhere. TDD: build + link check first.

### Acceptance criteria
| AC | Criterion | Proof |
|---|---|---|
| AC-9.1 | `/architecture` renders the system, agent and data diagrams, the latency budget and the 10k design | build + visual snapshot |
| AC-9.2 | Measured p50/p95 from the demo interview are shown, with the date of the run | page content check |
| AC-9.3 | README steps work from a clean clone on the VPS | run log |
| AC-9.4 | No broken links in README or the page | link checker |
| AC-9.5 | Every number on the page is tagged measured (with run) or design target | review checklist |
