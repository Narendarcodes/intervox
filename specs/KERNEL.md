# How these specs follow the Coding Kernel

Policy: Coding Kernel `kernel/SPEC.md` v0.2, `Narendarcodes/memory` branch `kernel/phase-2` @ae2b010 (pinned). Project profile: `kernel.profile.yaml` in this repo root.

Every spec carries a **Kernel** block:
- **Tier (preflight)**: C0–C3 by §6. Re-classified after the diff; risk only goes up.
- **Skills (§7)**: C2 = grill-with-docs → to-spec → to-tickets → tdd → independent review. C3 adds codebase design, an ADR, owner design sign-off, a security review and a retro.
- **Acceptance criteria**: numbered `AC-<task>.<n>`, each with the test or run that proves it. A task is done only when every AC reports PASSED with evidence bound to the exact tree (§13).
- **Tickets**: each PR stays ≤ 400 changed lines (warning threshold). Bigger tasks are split.
- **C3 only**: ADR in `docs/adr/`, threat notes, abuse-case tests, security pack review.
- **Research (§10)**: every external claim is tagged VERIFIED (URL, date) or ASSUMPTION. Model memory is never a source. C3 new dependencies need a licence, OSV and maintenance check before they are added.
- **Status words**: PASSED / FAILED / NOT RUN (reason) / BLOCKED (reason), and nothing else.

Owner rules on top of the kernel (19 Dec 2026): no pull request until the owner says so (branch commits only); no Docker; keys only in the VPS env.

## Tier summary
| Task | Tier | Why (kernel trigger) | ADR |
|---|---|---|---|
| iv-ci | C3 | CI/CD, secret scan, branch protection | ADR-007 |
| iv-5 | C3 | new module/boundary (engine), > 400 lines with tests | ADR-001 |
| iv-2b | C3 | schema/migration | ADR-002 |
| iv-6 | C3 | auth (invite tokens, consent gate), file upload, public API | ADR-004 |
| iv-4 | C3 | new dependencies, LLM prompt/tool surface, secrets/config | ADR-003 |
| iv-7 | C3 | LLM prompt surface (scoring) | ADR-005 |
| iv-8 | C3 | auth (recruiter passcode session), public API | ADR-006 |
| iv-9 | C1 | one static page + README, no behaviour change elsewhere | none |
| iv-10 | C0 | seed script docs, tag, recording outside the repo | none |

## Gaps found in the 18–19 Dec drafts (fixed in this revision)
1. No tier on any spec. 2. `done_when` was prose, not numbered ACs mapped to tests. 3. No ADRs, threat notes or abuse-case tests for C3 work. 4. External claims untagged (plugin, model names, licences). 5. No ticket split under 400 lines. 6. No secret scan in CI (kernel §16). 7. PLAN.md told agents to open PRs and squash-merge, which conflicts with the owner's no-PR rule. 8. `tasks.json` iv-3 still described Docker/Render. 9. No `kernel.profile.yaml` for this repo.
