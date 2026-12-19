# ADR-004: Candidate access: invite token, consent gate, resume upload

Status: proposed. Task: iv-6. Tier C3 (auth, upload, public API).

**Decision.** Candidates have no accounts. A single-use invite token (≥ 128-bit, URL-safe) grants access to one interview. `join` refuses until consent is stored (409). LiveKit tokens are room-scoped with a TTL of 2 h or less. Resume: PDF only, ≤ 5 MB, ≤ 20 pages, 5 s extraction timeout. The raw file is not kept after extraction; the eval copy is stripped of identity fields.
**Threats covered.** Guessing, reuse, upload bombs, double join (spec iv-6 A-6.1–A-6.5). **Not covered:** a candidate blocking strike messages in their own browser (listed as a known limit).
