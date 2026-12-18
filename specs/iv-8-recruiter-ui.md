# iv-8: Recruiter UI (list, create role, scorecard, ops)

Status: draft for owner review. Depends on: iv-7, design approval of r1–r4 in `design/v3/`. Design: DESIGN §39–41, reference Dribbble 11398840.

## Goal
A recruiter with the shared passcode creates a role (LLM-suggested questions and criteria, edited and locked), sends an invite, and reviews a scorecard with evidence, transcript, strike timeline and ops metrics, then records a decision.

## Interface
Routes: `/(recruiter)/interviews`, `/roles/new`, `/interviews/[id]`, `/ops/[id]`. API: `POST /roles/suggest` (JD → questions + criteria), `POST /roles`, `GET /interviews`, `GET /interviews/{id}` (transcript, evaluation, events), `POST /interviews/{id}/decision`, `GET /interviews/{id}/metrics`. Passcode → httpOnly session cookie.
Components: `InterviewTable`, `RoleBuilder` (`QuestionList`, `CriterionCard` with weight + 1–4 anchors), `CriterionScore`, `EvidenceQuote` (links to turn), `Transcript`, `StrikeTimeline`, `DecisionBar`, `LatencyChart`.

## done_when
Full flow on the VPS: create role → invite → candidate interview → scorecard with verified quotes → decision saved; screenshots of every r1–r4 state match the approved designs.

## Tests (first)
API route tests (auth, validation, decision once); component tests for score "not assessed" and low-confidence states; Playwright happy path with a seeded evaluated interview; visual snapshots per state.
