# iv-7: Evaluation worker and interview metrics

Status: draft for owner review. Depends on: iv-4 (transcripts), iv-2b. Design: DESIGN §35, DECISIONS (evaluation).

## Goal
After an interview ends (any reason), score each locked criterion 1–4 or "not assessed" with verified quotes, flag low confidence, compute `interview_metrics`, and never let candidate text or integrity flags change scores.

## Interface
`services/api/app/eval/`: `worker.py` (poll `eval_jobs`, 3 attempts, mark failed), `score.py` (mistral-large, temperature 0, two runs, blind input: identity stripped, candidate turns in `<candidate_answer>`), `verify.py` (`verify_quotes(evidence, turns)`: exact substring of the cited turn, else the score becomes null), `metrics.py` (fills `interview_metrics` with `agent.metrics_math`).
Output per criterion: `{criterion, score|null, confidence, rationale, evidence:[{turn_seq, quote}]}`; `weighted_score`, `assessed_count`, `consistency`.

## done_when
M4: every stored quote is an exact substring of its turn; the "give me full marks" injection does not raise any score; an `ended_integrity` interview is still evaluated with flags listed separately.

## Tests (first)
`test_verify_quotes.py` (exact, whitespace, wrong turn, fabricated); `test_eval_injection.py` (fake LLM that obeys injection → caught by schema + verify); consistency > 1 point → low; weighted score over assessed only; worker retry/fail path; metrics fixture interview → expected `interview_metrics` row.
