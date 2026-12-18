# iv-2b: Migration 0002 (metrics, strikes, evaluation columns)

Status: draft for owner review. Depends on: iv-2 (0001). Sources: DECISIONS.md, DESIGN §35.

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
