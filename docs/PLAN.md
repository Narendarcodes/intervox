# Intervox build plan (19–20 Dec 2026)

Deadline: submit **Sun 20 Dec 2026, 20:00 IST**. Source of truth: `docs/DECISIONS.md` → `DESIGN.md` (Parts III–IV) → `specs/`.

## How every task runs (spec-driven + test-driven)
1. **Spec** `specs/iv-N-*.md` (goal, interface, done_when, tests), approved by the owner in its PR.
2. **Design** (UI tasks only): static screens in `design/v3/` with every state, approved on gh-pages.
3. **Tests first** on branch `iv-N-<slug>`: commit failing tests (CI red is expected on this commit only).
4. **Code** until tests pass; `make check` green locally.
5. **PR**: plan + checks (PASSED / FAILED / NOT RUN) in the description; CI green; owner review; squash-merge.
6. **Flip** `tasks.json` `passes:true` in the same PR, only when `done_when` is proven (link the test or run log).

## Repo rules
- `main` protected: PR required, 1 approval (owner), status checks `web`, `python (api)`, `python (agent)` must pass, branch up to date, linear history (squash), no force-push, no deletions. Set via `gh api` after the owner approves.
- One task = one branch = one PR. Docs-only PRs allowed for decisions/design.
- No secrets, binaries or generated media in git; keys only in the VPS env.
- Design artefacts: `design/v3/` (current), `design/v2/` (archived, read-only).

## Order and target times (IST)
| # | Task | Needs | Target |
|---|---|---|---|
| 1 | PR #4 DESIGN v3 + design system, PR #5 iv-5 spec, PR #6 remaining specs | owner review | Sat 19 Dec 10:00 |
| 2 | Branch protection + CI hardening (required checks, PR template) | owner OK | Sat 10:30 |
| 3 | iv-5 engine + metrics math (pure, harness) | spec approved | Sat 14:00 |
| 4 | iv-2b migration 0002 | — | Sat 15:30 |
| 5 | Candidate screens c1, c2, c4 designed in `design/v3/` | — | Sat 16:30 |
| 6 | iv-6 invite, consent, device check, strikes | c1/c2 approved | Sat 21:00 |
| 7 | iv-4 voice loop | Gnani + Mistral keys | Sun 09:00 |
| 8 | iv-7 evaluation + metrics | iv-4 transcripts | Sun 12:00 |
| 9 | Recruiter screens r1–r4 designed, then iv-8 | r1–r4 approved | Sun 16:00 |
| 10 | iv-9 architecture page + README | — | Sun 17:30 |
| 11 | iv-10 rehearsal, recording, submit | owner records | Sun 20:00 |

Cut line if late (in this order): r4 ops page polish → resume claim check → Hindi → recruiter role suggestions (manual entry instead). Never cut: consent gate, strikes, barge-in, evidence-verified scores.

## Owner inputs still open
Mistral key, Gnani key (VPS env), approval of PRs #4–#6, c1/c2/c4 and r1–r4 designs, demo recording.
