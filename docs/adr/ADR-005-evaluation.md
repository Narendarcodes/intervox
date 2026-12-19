# ADR-005: Evidence-verified, blind LLM evaluation

Status: proposed. Task: iv-7. Tier C3 (LLM prompt surface).

**Decision.** Mistral large, temperature 0, two runs per interview. Input is blind (no name, email or phone) and candidate turns are wrapped as data. Each score must cite quotes, and `verify_quotes` accepts only exact substrings of the cited turn; otherwise the score is null. A gap of more than 1 point between runs marks the score low confidence. Integrity flags are shown apart and never change scores.
**Consequences.** Some criteria end "not assessed" rather than guessed. Costs two large-model calls per interview.
