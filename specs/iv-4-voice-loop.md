# iv-4: Agent voice loop (Gnani + Mistral + engine)

Status: draft for owner review. Depends on: iv-5 (engine), iv-2b, keys (Gnani, Mistral) in VPS env. Design: docs/AGENT.md.

## Goal
The LiveKit Agents worker runs a full interview by voice: Gnani STT/TTS through `livekit-plugins-gnani`, the pure engine driving every move, `decide()` on mistral-small, checkpoints and per-turn metrics in Postgres.

## Interface
`services/agent/agent/`: `main.py` (session + InterviewerAgent with `on_user_turn_completed` → runner, `StopResponse`), `runner.py` (event → `engine.step` → actions in order; 1 s Tick), `planner.py`, `llm.py`, `store.py`, `metrics.py`, `strikes.py`, `state_pub.py`, `prompts.py`. Contracts exactly as AGENT.md §2–§7.

## done_when
- A 2-minute real conversation on the VPS: greeting, 2 questions, one probe, goodbye; `turns` and `turn_metrics` rows present.
- Barge-in stops playback in < 300 ms (logged), M2.
- Kill the worker mid-answer → rejoin → same `q_index`, transcript intact, M3.
- Fake-provider run of every iv-5 harness scenario passes in CI without keys.

## Tests (first)
- Runner executes actions in order and checkpoints before each `Say` (fake session).
- Planner: schema-valid JSON, retry on invalid, `DecideFailed` on timeout; injection fixture never yields `close`.
- Spoken "repeat" regex. Attribute contract snapshot.
- Day-one spike (not a test): does `livekit-plugins-gnani` allow reopening STT per question? Record the answer in AGENT.md §5.
