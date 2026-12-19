# ADR-002: Migration 0002 with CHECK constraints, reversible

Status: proposed. Task: iv-2b. Tier C3 (schema).

**Decision.** One Alembic revision adds `interview_metrics`, metric columns, eval columns and new status/event kinds. Allowed values are text columns with CHECK constraints (not Postgres ENUM types), so later additions are a constraint swap rather than `ALTER TYPE`. Downgrade drops what upgrade added.
**Consequences.** Downgrade loses metrics data. That is acceptable before submission and is written in the migration docstring. After submission, downgrades need the owner's approval.
