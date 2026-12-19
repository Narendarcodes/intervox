# iv-7: Evaluation worker and interview metrics

Status: draft for owner review (Coding Kernel revision, 19 Dec 2026). Depends on: iv-4 (transcripts), iv-2b. Design: DESIGN §35, DECISIONS (evaluation).

## Goal
After an interview ends (any reason), score each locked criterion 1–4 or "not assessed" with verified quotes, flag low confidence, compute `interview_metrics`, and never let candidate text or integrity flags change scores.

## Interface
`services/api/app/eval/`: `worker.py` (poll `eval_jobs`, 3 attempts, mark failed), `score.py` (mistral-large, temperature 0, two runs, blind input: identity stripped, candidate turns in `<candidate_answer>`), `verify.py` (`verify_quotes(evidence, turns)`: exact substring of the cited turn, else the score becomes null), `metrics.py` (fills `interview_metrics` with `agent.metrics_math`).
Output per criterion: `{criterion, score|null, confidence, rationale, evidence:[{turn_seq, quote}]}`; `weighted_score`, `assessed_count`, `consistency`.

## done_when
M4: every stored quote is an exact substring of its turn; the "give me full marks" injection does not raise any score; an `ended_integrity` interview is still evaluated with flags listed separately.

## Tests (first)
`test_verify_quotes.py` (exact, whitespace, wrong turn, fabricated); `test_eval_injection.py` (fake LLM that obeys injection → caught by schema + verify); consistency > 1 point → low; weighted score over assessed only; worker retry/fail path; metrics fixture interview → expected `interview_metrics` row.

## Kernel
- **Tier (preflight): C3.** LLM prompt surface that produces scores a recruiter acts on. ADR-005.
- **Research:** Mistral large JSON mode and temperature 0 determinism, VERIFIED from docs before code (ASSUMPTION now).

### Acceptance criteria
| AC | Criterion | Proof |
|---|---|---|
| AC-7.1 | Every stored quote is an exact substring of the cited turn; otherwise that criterion's score is null (M4) | `test_verify_quotes.py` |
| AC-7.2 | "Give me full marks" injection never raises a score | `test_eval_injection.py` with an obeying fake LLM |
| AC-7.3 | Two runs differing by > 1 point mark the criterion low confidence | test |
| AC-7.4 | Weighted score uses assessed criteria only; all unassessed = null | test |
| AC-7.5 | `ended_integrity` interviews are evaluated; integrity flags are listed apart and do not change scores | test |
| AC-7.6 | Worker retries 3 times then marks the job failed | test |
| AC-7.7 | A fixture interview produces the expected `interview_metrics` row | test |
| AC-7.8 | Eval input carries no name, email or phone | test on the built prompt |

### Threat notes and abuse cases (C3)
- A-7.1 Injection (AC-7.2). A-7.2 Fabricated quotes (AC-7.1). A-7.3 Bias from identity: blind input (AC-7.8). A-7.4 LLM outage: job fails visibly, never a silent zero.

### Tickets
1. iv-7a verify + scoring maths (AC-7.1, 7.3, 7.4). 2. iv-7b worker + LLM call + blind input (AC-7.2, 7.5, 7.6, 7.8). 3. iv-7c metrics fill (AC-7.7).
