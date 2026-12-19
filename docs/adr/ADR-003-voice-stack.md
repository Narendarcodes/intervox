# ADR-003: Voice stack: LiveKit Agents + livekit-plugins-gnani + Mistral

Status: proposed. Task: iv-4. Tier C3 (new dependencies, LLM surface, secrets).

**Context.** The assignment is for Gnani.ai. Speech must be Gnani; owner decisions name Mistral small (decide) and large (eval).
**Decision.** STT/TTS only through `livekit-plugins-gnani`; planner on Mistral small with JSON output, one retry, 3 s timeout; keys only in the VPS env.
**Must be VERIFIED before the dependency is added (all ASSUMPTION today):** the package exists on PyPI and is maintained, licence permits use, no OSV advisories, and it is compatible with `livekit-agents>=1.2,<2`. Mistral model ids and JSON mode per docs.mistral.ai.
**Fallback if the plugin fails verification.** Stop and ask the owner. No silent switch to another vendor.
**Consequences.** CI runs without keys using fake providers. Live ACs are BLOCKED until the keys are in the env.
