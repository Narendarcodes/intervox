<!-- Source: github.com/forrestchang/andrej-karpathy-skills (Karpathy LLM-coding guidelines), verbatim. Project rules: AGENTS.md -->
# CLAUDE.md

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.


---
## Project-specific
See `AGENTS.md` for intervox rules. Spec: `DESIGN.md`. Work one task from `tasks.json` at a time.

## Product rules (owner)
No hardcoding
• Never hardcode data the user sees or the app depends on: no mock or sample data, fake fallbacks (value || 42), placeholder names, invented stats, fake success responses, simulated saves (setTimeout), or test-shaped answers in runtime code.
• Read values from the database, the API, config or env. If the real source isn't ready, show an honest empty or error state and tell me. Never fake it.
• Mocks and fixtures belong in tests only.
• Before saying a task is done, run Potemkin on your diff: uvx --from git+https://github.com/codesphere-u/potemkin potemkin . --diff HEAD --fail-on high. Fix every high or critical finding, or explain why it is a false positive.

User-facing copy
• Every word on screen is written for the end user (candidate or recruiter), never for the developer or an AI assistant.
• Never show in the UI: MVP, mock, stub, demo mode, TODO, coming soon, wired to, backend, API, endpoint, webhook, model names (Mistral, Gnani, LiveKit), latency numbers, debug info, or explanations of how the app was built. Ops metrics belong on the recruiter ops page only, in plain words.
• Use Copywise whenever you create or change text a person sees in the interface.
• Never show a question count to the candidate.

Way of working
• Ponytail is on: the smallest change that works, reuse before adding.
• For LiveKit code, check the LiveKit docs MCP and the LiveKit skills first. Never rely on memory for LiveKit APIs.
• Tests first, small tickets, and report each acceptance check as PASSED, FAILED, NOT RUN or BLOCKED.
