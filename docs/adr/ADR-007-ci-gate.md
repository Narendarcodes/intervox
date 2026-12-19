# ADR-007: CI gate, secret scan and branch protection

Status: proposed. Task: iv-ci. Tier C3 (CI/CD).

**Decision.** CI adds a gitleaks secret scan on every push, a coverage gate for `engine.py`/`metrics_math.py`, and the existing web/api/agent jobs. Branch protection on `main` (rules in docs/PLAN.md) is applied only on the owner's word, as is any push.
**Research.** gitleaks licence (ASSUMPTION: MIT) and action version VERIFIED before adding.
