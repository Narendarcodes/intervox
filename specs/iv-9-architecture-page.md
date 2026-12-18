# iv-9: Architecture page and README

Status: draft for owner review. Depends on: none (content from DESIGN, AGENT.md).

## Goal
`/architecture` explains the system to a reviewer in five minutes: system diagram, agent diagram, data model, latency budget with measured numbers, strike rules, and the 10k-concurrent design (not built). README covers setup, run, tests and decisions.

## Interface
`apps/web/app/architecture/page.tsx` (static, design tokens), SVGs from `docs/`. README sections: what it is, demo link, run locally, tests, architecture, decisions, limits.

## done_when
Page renders all diagrams and the 10k section; README steps work from a clean clone on the VPS; measured p50/p95 from the demo interview shown.

## Tests
Build passes; link checker on README and page; visual snapshot.
