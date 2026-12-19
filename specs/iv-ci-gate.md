# iv-ci: CI gate, secret scan, coverage, branch protection

Status: draft for owner review. Depends on: none. ADR-007.

## Goal
The kernel gate (§13) runs the same way locally (`make check`) and in CI, adds a secret scan, and can be applied as branch protection on the owner's word.

## Kernel
- **Tier (preflight): C3.** CI/CD and a new tool (gitleaks).
- **Research:** gitleaks licence and GitHub Action version, VERIFIED before adding (ASSUMPTION now).

### Acceptance criteria
| AC | Criterion | Proof |
|---|---|---|
| AC-ci.1 | `make check` runs lint, typecheck and tests for web, api and agent, and exits non-zero on any failure | local run log |
| AC-ci.2 | Secret scan runs locally and in CI; a planted fake key in a test branch fails it | run log (planted key never committed to a pushed branch) |
| AC-ci.3 | Coverage gate: `engine.py` and `metrics_math.py` ≥ 95% | CI log |
| AC-ci.4 | Evidence file per gate run: command, exit code, times, tool versions, last 50 lines, tier | file in `.kernel/evidence/` (gitignored) |
| AC-ci.5 | Branch protection rules written in PLAN.md; applied only on the owner's word | owner confirmation |

### Abuse cases
A-ci.1 A workflow change that skips a job: required checks list in branch protection. A-ci.2 A secret in history: gitleaks runs over the full history once, and findings go to the owner.
