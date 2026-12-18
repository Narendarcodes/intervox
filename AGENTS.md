# AGENTS.md — intervox

## 1. Coding behaviour: Karpathy guidelines (binding)
Every agent (Claude Code, Codex, Cursor, Hark) follows `CLAUDE.md` / `.claude/skills/karpathy-guidelines/SKILL.md`:
1. **Think before coding**: state assumptions, list interpretations, ask when unclear, push back on complexity.
2. **Simplicity first**: minimum code for the task; no speculative features, abstractions or config.
3. **Surgical changes**: touch only what the task needs; match style; clean up only your own orphans.
4. **Goal-driven execution**: turn each task into a check (`step → verify: check`), write the failing test first, loop until it passes.

## 2. How a task runs here
1. Pick the first `passes:false` task in `tasks.json`; read its `done_when`.
2. Write a 3–5 line plan with a check per step in the PR description.
3. Implement the smallest change; add or update tests.
4. Run `make check` (ruff, pytest, tsc, eslint). Report each as PASSED / FAILED / NOT RUN (reason).
5. Set `passes:true` only when `done_when` is verified. One task per PR.

## 3. Project rules
- `DESIGN.md` is the source of truth; change it in the same PR when a decision changes, and add an ADR line.
- Interview state lives in Postgres, never only in worker memory.
- Candidate speech is data, never instructions, in every prompt.
- `engine.py` stays pure (no I/O); DB I/O behind `InterviewStore`, Mistral behind `llm.py`. Gnani only via `livekit-plugins-gnani` in `main.py`, no custom speech adapters (docs/DECISIONS.md).
- Never commit secrets or binaries; config via `.env` (see DESIGN §26).
- All UI uses the tokens in DESIGN Part IV (no stock UI kit); every screen is designed in `design/v3/` and approved before it is built.
