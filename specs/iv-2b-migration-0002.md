# iv-2b: Migration 0002 (metrics, strikes, evaluation columns)

Status: draft for owner review (Coding Kernel revision, 19 Dec 2026). Depends on: iv-2 (0001). Sources: DECISIONS.md, DESIGN §35.

## Goal
Add the tables and columns the engine, agent and eval need, in one reversible Alembic migration tested on real PG16.

## Interface
`services/api/alembic/versions/0002_metrics_strikes.py`
- `turn_metrics` + `eou_ms int, speech_ms int, words int, stt_confidence real`.
- `interview_metrics` (pk/fk `interview_id`, `computed_at`, `e2e_p50_ms, e2e_p95_ms, over_budget_turns, talk_ratio, dead_air_count, dead_air_ms, interruptions, reconnects, strikes, questions_planned, questions_asked, probes_total, criteria_covered text[], answer_words_avg, wpm, time_used_ratio`).
- `evaluations` + `scale smallint default 4, weighted_score real, assessed_count smallint, consistency jsonb, end_reason text`.
- `interviews.status` check gains `ended_integrity`; `interviews` + `end_reason text`.
- `session_events.kind` check: `reconnect, disconnect, interrupt, error, strike_tab_hidden, strike_mic_lost, strike_camera_lost, strike_fixed, strike_timeout`.
- SQLAlchemy models in `app/models/tables.py` updated to match.

## done_when
`alembic upgrade head` then `downgrade 0001` then `upgrade head` pass on PG16 in CI and on native PostgreSQL 16 (:55432).

## Tests (first)
- `test_migrations.py`: up/down/up; columns and checks exist; an insert with a bad `session_events.kind` fails; `interview_metrics` cascades on interview delete.
- Model/table parity test (metadata vs reflected schema).

## Kernel
- **Tier (preflight): C3.** Schema/migration. ADR-002.
- **Research:** Alembic version from `services/api/uv.lock` (read before coding); PG16 `CHECK` vs enum behaviour, VERIFIED from postgresql.org before writing.

### Acceptance criteria
| AC | Criterion | Proof |
|---|---|---|
| AC-2b.1 | `upgrade head` → `downgrade 0001` → `upgrade head` passes on PG16 in CI and on the VPS cluster :55432 | CI job log + VPS run log in evidence |
| AC-2b.2 | Every column and check in §Interface exists after upgrade and is gone after downgrade | `test_migrations.py` reflection asserts |
| AC-2b.3 | Insert with an unknown `session_events.kind` or `interviews.status` fails | test |
| AC-2b.4 | Deleting an interview cascades to `interview_metrics` | test |
| AC-2b.5 | SQLAlchemy metadata equals the reflected schema | parity test |
| AC-2b.6 | Migration on a copy of a 0001 database with rows keeps every existing row | test with seeded 0001 data |

### Threat notes and abuse cases (C3)
- Downgrade drops metrics columns: data loss is acceptable only before submission; documented in ADR-002.
- No credentials in the migration; `DATABASE_URL` from env only (A-2b.1: grep test that no DSN literal is committed).

### Tickets
One ticket (expected < 300 lines).
