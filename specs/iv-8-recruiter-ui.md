# iv-8: Recruiter UI (list, create role, scorecard, ops)

Status: draft for owner review (Coding Kernel revision, 19 Dec 2026). Depends on: iv-7, design approval of r1–r4 in `design/v3/`. Design: DESIGN §39–41, reference Dribbble 11398840.

## Goal
A recruiter with the shared passcode creates a role (LLM-suggested questions and criteria, edited before saving), sends an invite, and reviews a scorecard with evidence, transcript, strike timeline and ops metrics, then records a decision.

## Interface
Routes: `/(recruiter)/interviews`, `/roles/new`, `/interviews/[id]`, `/ops/[id]`. API: `POST /roles/suggest` (JD → questions + criteria), `POST /roles`, `GET /interviews`, `GET /interviews/{id}` (transcript, evaluation, events), `POST /interviews/{id}/decision`, `GET /interviews/{id}/metrics`. Passcode → httpOnly session cookie.
Components: `InterviewTable`, `RoleBuilder` (`QuestionList`, `CriterionCard` with weight + 1–4 anchors), `CriterionScore`, `EvidenceQuote` (links to turn), `Transcript`, `StrikeTimeline`, `DecisionBar`, `LatencyChart`.

## done_when
Full flow on the VPS: create role → invite → candidate interview → scorecard with verified quotes → decision saved; screenshots of every r1–r4 state match the approved designs.

## Tests (first)
API route tests (auth, validation, decision once); component tests for score "not assessed" and low-confidence states; Playwright happy path with a seeded evaluated interview; visual snapshots per state.

## Kernel
- **Tier (preflight): C3.** Auth (shared passcode → session cookie) and public API. ADR-006. UI work also needs owner design sign-off on r1–r4 first.

### Acceptance criteria
| AC | Criterion | Proof |
|---|---|---|
| AC-8.1 | Every recruiter route and API needs the session; without it 401 / redirect | API + Playwright |
| AC-8.2 | Create role: suggested questions and criteria are editable before saving; a saved role can be edited anytime (ADR-6) and deleted only while no interview references it | API tests |
| AC-8.3 | Scorecard shows each criterion's score or "not assessed", low-confidence flag, quotes linking to their turn | component tests |
| AC-8.4 | Decision can be saved once; a second save is 409 | API test |
| AC-8.5 | Ops view shows p50/p95 e2e and over-budget turns from `interview_metrics` | component test |
| AC-8.6 | Full flow on the VPS: create role → invite → interview → scorecard → decision | run log + screenshots |
| AC-8.7 | Each r1–r4 state matches the approved design | visual snapshots reviewed by the owner |

### Threat notes and abuse cases (C3)
- A-8.1 Passcode brute force: 5 tries per minute per IP, then 429; tested.
- A-8.2 Cookie: httpOnly, Secure, SameSite=Lax, 12 h; asserted.
- A-8.3 CSRF on decision/role POSTs: SameSite plus an origin check; tested.
- A-8.4 Transcript text rendered as text, never HTML (XSS); tested with a `<script>` answer.

### Tickets
1. iv-8a auth + list (AC-8.1). 2. iv-8b role builder (AC-8.2). 3. iv-8c scorecard + decision (AC-8.3, 8.4). 4. iv-8d ops view + full flow (AC-8.5–8.7).
