# ADR-001: Interview flow as a pure state machine

Status: proposed (owner sign-off needed). Task: iv-5. Tier C3 (new module/boundary).

**Context.** Flow rules (probes, time budget, strikes, pause, resume) must be provable for M2/M3 without audio, network or keys, and survive a worker restart.
**Decision.** `engine.step(plan, state, event, now_ms) -> (state, actions)` is pure, standard library only. The agent turns real signals into events and executes actions. State is checkpointed as JSON (`interviews.state`, v1) with deadlines stored as time left.
**Alternatives.** Logic inside LiveKit callbacks (untestable without media, lost on restart). A workflow engine such as Temporal (new infrastructure, and no Docker is allowed).
**Consequences.** Every scenario runs in milliseconds in CI. The agent must not hold any flow state of its own. The LLM only advises (`Decided`); the engine enforces the caps.
