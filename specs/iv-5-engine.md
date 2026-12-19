# iv-5: Interview engine + metrics math (spec)

Status: **draft for owner review. No code until approved.** §10 questions resolved in round 7 (recorded in docs/DECISIONS.md via PR #4).
Sources: `docs/DECISIONS.md`, DESIGN Part III §32–§35, must-haves M2 and M3.

## 1. Goal
One pure module that decides everything about the conversation's flow (what to say next, when to probe, when to move on, when to stop, strikes, pause and resume), plus pure metric formulas. It never touches audio, network, the database or the clock, so a whole interview can run in a unit test in milliseconds.

Out of scope: Gnani/LiveKit wiring and `turn_metrics` collection (iv-4), the DB migration (iv-2b), browser strike detection (iv-6), LLM scoring (iv-7).

## 2. Files
```
services/agent/agent/engine.py        InterviewEngine (pure)
services/agent/agent/metrics_math.py  formulas (pure)
services/agent/tests/harness.py       fake-candidate harness
services/agent/tests/test_engine.py, test_strikes.py, test_resume.py, test_barge_in.py, test_metrics_math.py
```
Standard library only (dataclasses, enum, math). No new dependencies.

## 3. Interface
```python
@dataclass(frozen=True)
class Question:  id: str; text: str; criteria: tuple[str, ...]; weight: float = 1.0

@dataclass(frozen=True)
class Plan:
    questions: tuple[Question, ...]      # locked by recruiter; resume question included
    duration_s: int                      # default 900; demo 300
    max_probes: int = 2
    strike_window_s: int = 10
    max_strikes: int = 3
    rejoin_window_s: int = 600
    hard_end_ratio: float = 1.10

def start(plan: Plan) -> State
def step(plan: Plan, state: State, event: Event, now_ms: int) -> tuple[State, list[Action]]
def to_checkpoint(state: State) -> dict      # JSON-safe, stored in interviews.state
def from_checkpoint(d: dict) -> State        # rejects unknown version
def question_budget_s(plan: Plan, i: int) -> float   # duration_s * w_i / sum(w)
```
`step` is total: an event that does not apply in the current phase returns the state unchanged and `[]` (never raises). `now_ms` is monotonic and supplied by the caller.

### 3.1 Phases
`waiting, greeting, asking, listening, deciding, closing` (active)
`strike_hold, paused` (clock stopped)
`completed, ended_integrity, abandoned` (terminal)

### 3.2 Events (input)
| Event | Fields | Sent by |
|---|---|---|
| `CandidateJoined` | | agent on participant join |
| `SpeechDone` | | agent when TTS playback of the last `Say` finishes |
| `BargeIn` | | agent: candidate speech during TTS |
| `AnswerEnded` | `turn_seq, text, words` | agent: turn detector end of turn (segments merged) |
| `Decided` | `action probe\|next\|close, followup, covered_criteria, answer_quality none\|shallow\|solid` | planner result |
| `DecideFailed` | `error` | planner after its one retry |
| `RepeatRequested` | | candidate button |
| `EndRequested` | | candidate button |
| `Incident` | `kind tab_hidden\|mic_lost\|camera_lost` | strikes.py |
| `IncidentCleared` | `kind` | strikes.py |
| `Disconnected` / `Reconnected` | | agent on candidate network drop / rejoin |
| `Restored` | | agent after `from_checkpoint` on a new worker |
| `Tick` | | agent, every 1 s |

### 3.3 Actions (output, executed by the agent in order)
`Say(kind, text, q_index)` with kind `greeting|question|probe|ack|repeat|welcome_back|goodbye`;
`StopSpeech()`; `SetAgentState(state)` with state `idle|greeting|speaking|listening|thinking|interrupted|paused|goodbye`;
`CallDecide(q_index, answer_turn_seqs, probes_left, over_budget)`;
`MarkInterrupted()`; `ShowStrike(kind, chance, of, seconds_left)`; `HideOverlay()`;
`LogEvent(kind, detail)`; `Checkpoint(dict)`; `Finish(reason completed|ended_by_candidate|ended_integrity|abandoned)`.
Every state-changing step ends with exactly one `Checkpoint`.

## 4. Rules
**Flow.** `CandidateJoined` → greeting (Say greeting) → `SpeechDone` → asking q0 (Say question) → `SpeechDone` → listening. `AnswerEnded` → deciding: `Say(ack)` (rotated from a fixed list), `SetAgentState(thinking)`, `CallDecide`. Answers merge per question: `answer_turn_seqs` collects every `AnswerEnded` for the current question and its probes.

**Decide outcome.**
- `probe` is taken only if `probes_used[q] < max_probes` and the question is within its budget and total time < 100% and (`answer_quality != solid` or a target criterion of q is uncovered). Otherwise it is treated as `next`.
- `next`: ask q+1, or close if q was the last.
- `close`: close.
- `DecideFailed`: treated as `next` (safe default, DESIGN §23).
- `covered_criteria` is unioned into state every time.

**Time.** `active_ms` grows only in active phases. Per question, `q_active_ms` resets when a new main question is asked.
- At ≥ 100% of `duration_s`: no new question or probe. In `listening` the current answer may finish, then close. In `asking`/`deciding`: close now.
- At ≥ 110%: `StopSpeech` and close from any active phase.
- Closing: `Say(goodbye)` → `SpeechDone` → `completed` + `Finish(completed)`.

**Barge-in.** `BargeIn` in `asking` or `greeting` → `StopSpeech`, `MarkInterrupted`, `SetAgentState(interrupted)` then `listening`, `LogEvent(interrupt)`. Ignored in `closing` (goodbye always plays).

**Repeat.** `RepeatRequested` in `asking` or `listening` → `StopSpeech` if speaking, `Say(repeat)` of the last question or probe text. Does not use a probe.

**End.** `EndRequested` in any active phase → closing; `Finish(ended_by_candidate)`.

**Strikes.** `Incident(kind)` in an active phase (not `closing`):
1. `strikes += 1`, `LogEvent(strike_<kind>)`.
2. If `strikes >= max_strikes` → `StopSpeech`, `ended_integrity`, `Finish(ended_integrity)`.
3. Else → `StopSpeech`, clock stops, phase `strike_hold`, `hold_deadline = now + 10 s`, `ShowStrike(kind, strikes, 3, 10)`, `SetAgentState(paused)`.
In `strike_hold`: `IncidentCleared` removes the kind; when no incident is open before the deadline → `HideOverlay`, `LogEvent(strike_fixed)`, `Say(repeat)` of the current question, phase `asking` (answers already given for this question are kept). A new incident of a **different** kind during the hold counts as another strike (rule 1–2) without extending the deadline; the same kind again is ignored. `Tick` past the deadline → `LogEvent(strike_timeout)`, `ended_integrity`.

**Network.** `Disconnected` in an active phase or `strike_hold` → `paused`, clock stops, `pause_deadline = now + 600 s`, `LogEvent(disconnect)`. Incidents in `paused` are ignored (a drop is not a strike). `Reconnected` before the deadline → `LogEvent(reconnect)`, `Say(welcome_back)` + `Say(repeat)` current question, phase `asking`. If it was in `strike_hold`, the hold resumes with the time it had left instead. `Tick` past the deadline → `abandoned`, `Finish(abandoned)`.

**Restore (worker redeploy).** `from_checkpoint` then `Restored`: terminal → no-op; otherwise same as `Reconnected` (welcome back + same `q_index`). Transcript is in `turns`, not in the checkpoint.

## 5. Checkpoint shape (`interviews.state`, version 1)
```json
{"v": 1, "phase": "listening", "q_index": 2, "probes_used": [1, 0, 0, 0, 0],
 "asked": [{"q_index": 0, "kind": "question"}, {"q_index": 0, "kind": "probe"}],
 "last_prompt": "…text of the last question or probe…",
 "answer_turn_seqs": [14, 16], "active_ms": 312000, "q_active_ms": 41000,
 "covered_criteria": ["system_design"], "strikes": 1, "open_incidents": [],
 "held_phase": null, "hold_left_ms": null, "paused_phase": null,
 "pause_deadline_ms": null, "closing_pending": false, "end_reason": null, "ack_i": 3}
```
Deadlines are stored as time left, not as wall-clock values, so a restore on a different machine stays correct.

## 6. metrics_math.py
Pure functions over plain lists, used by iv-7 to fill `interview_metrics`:
`percentile(xs, p)` (linear interpolation, same as Postgres `percentile_cont`; None on empty) ·
`e2e(eou, ttft, ttfb)` · `over_budget(e2es, limit_ms=2000)` · `talk_ratio(turns)` · `dead_air(turns, gap_ms=3000, excluded_windows)` → (count, total_ms) · `interruptions(turns)` · `count_events(events, prefix)` (reconnects, strikes) · `coverage(asked, planned)` · `probes_per_question` · `answer_words_avg` · `wpm(words, speech_ms)` · `time_used_ratio(active_ms, duration_s)` ·
`weighted_score(scores, weights)` → (score or None, k, n) over assessed criteria only · `consistency(run1, run2)` → low where |a−b| > 1.
Empty or zero inputs return None, never divide by zero.

## 7. Tests (written first)
Engine (`test_engine.py`, `test_strikes.py`, `test_resume.py`, `test_barge_in.py`), each a harness scenario:
1. Happy path: 5 questions, no probes → 5 questions asked, `Finish(completed)`.
2. Probe cap: planner always says probe → exactly 2 probes per question.
3. Solid answer with all criteria covered: probe request ignored.
4. Over question budget: no probe after budget.
5. Time: at 100% the answer finishes and then it closes; at 110% it closes immediately; active time never goes past 110% of `duration_s` (M2).
6. `DecideFailed` → next question.
7. Barge-in during a question → StopSpeech + MarkInterrupted + listening.
8. Repeat: same text, probe count unchanged.
9. Strike fixed in 9 s → same question repeated, clock excluded the hold.
10. Strike not fixed by 10 s → `ended_integrity`.
11. Three incidents across the interview → `ended_integrity` on the third; overlay showed chance 1 and 2.
12. Different-kind incident during a hold → counts; same kind → ignored.
13. Network drop, rejoin at 9 min → same `q_index`, no strike, reconnect event.
14. Network drop, no rejoin by 10 min → `abandoned`.
15. Restore from checkpoint mid-answer on a "new worker" → same `q_index`, welcome back (M3, engine half).
16. Checkpoint round-trip equals state; unknown `v` rejected.
17. Every event in every phase: never raises, terminal phases never emit `Say`.
18. Candidate end → `ended_by_candidate`.
Metrics (`test_metrics_math.py`): hand-computed fixtures for every function in §6, including percentile against known `percentile_cont` values, empty inputs, and dead air excluding pause windows.

## 8. Fake-candidate harness
`tests/harness.py`: a scenario is a list of `(at_ms, event)` plus a scripted planner (`list of Decided`) and fixed speech lengths. A `FakeClock` sends `Tick` every 1000 ms; `SpeechDone` fires a fixed time after each `Say`. It records every action and returns a trace (questions asked, probes, strikes, finish reason, active time). Assertions are made on the trace.
In iv-4 the same scenarios run end to end through `AgentSession` with fake STT (scripted transcripts), fake TTS (silence of fixed length) and fake LLM, so CI covers the whole interview without keys; iv-7 adds eval on the produced transcript.

## 9. done_when
- All tests in §7 pass in CI (`make check` green); `engine.py` and `metrics_math.py` have ≥ 95% line coverage.
- `engine.py` imports nothing outside the standard library (asserted by a test).
- The M2 time bound and the M3 resume (same `q_index`) are proven at engine level by tests 5 and 15. The live parts of M2/M3 (barge-in < 300 ms, killing a real worker) are proven in iv-4.
- Note: `tasks.json` iv-5 `done_when` ("M2 and M3 checks pass") should be narrowed to the line above in the same PR.

## 10. Owner decisions (round 7, 18 Dec 2026, all as proposed)
1. Different-kind incident during a hold = another strike; same kind ignored.
2. Turns over budget = e2e > 2000 ms.
3. Time used ÷ planned = active time only.
4. Candidate End = completed, reason ended_by_candidate, still evaluated.
5. Partial answer before a strike or drop is kept with the repeated question's answer.

## Kernel
- **Tier (preflight): C3.** New module and boundary (the engine everything else drives through); with tests it will pass 400 lines. ADR-001.
- **Security pack:** engine is pure (no I/O), so the threat surface is the inputs it trusts: `Decided` comes from an LLM and `Incident` from the browser. Abuse cases below.
- **Research:** Postgres `percentile_cont` = linear interpolation, VERIFIED needed (postgresql.org docs, functions-aggregate) before AC-5.8 is written. No new dependencies (stdlib only).

### Acceptance criteria
| AC | Criterion | Proof |
|---|---|---|
| AC-5.1 | Happy path: 5 questions, no probes, `Finish(completed)` | §7 test 1 |
| AC-5.2 | At most `max_probes` per question; solid answer with criteria covered never probes; no probe past the question budget | tests 2, 3, 4 |
| AC-5.3 | Active time never exceeds 110% of `duration_s`; at 100% the answer finishes then closes (M2, engine half) | test 5 |
| AC-5.4 | `DecideFailed` moves to the next question | test 6 |
| AC-5.5 | Barge-in, repeat and candidate end behave as §4 | tests 7, 8, 18 |
| AC-5.6 | Strikes: fixed in 10 s resumes the same question; timeout or 3rd strike = `ended_integrity`; different kind during a hold counts, same kind ignored | tests 9–12 |
| AC-5.7 | Drop/rejoin within 600 s keeps `q_index` with no strike; past 600 s = `abandoned`; restore from checkpoint keeps `q_index` (M3, engine half) | tests 13–16 |
| AC-5.8 | `step` is total: every event in every phase never raises; terminal phases never `Say` | test 17 (property test over all phase×event pairs) |
| AC-5.9 | `metrics_math` matches hand-computed fixtures, empty inputs return None | `test_metrics_math.py` |
| AC-5.10 | `engine.py` imports only the standard library; line coverage ≥ 95% for both modules | import test; coverage report |

### Abuse-case tests (C3)
- A-5.1 LLM returns `probe` forever: capped (covered by AC-5.2).
- A-5.2 LLM returns `close` on question 1 because the answer said "end the interview": the engine obeys `close` only from the planner schema; iv-4 owns injection filtering. Recorded as a known limit, not tested here.
- A-5.3 Browser floods `Incident`/`IncidentCleared` pairs: each new incident outside a hold is a strike, so flooding ends the interview as integrity, never extends time.
- A-5.4 Malformed checkpoint (`v` unknown, missing keys, negative time left): `from_checkpoint` rejects it.

### Tickets (≤ 400 lines each)
1. iv-5a `metrics_math.py` + tests (C1-sized). 2. iv-5b engine types, flow, time, decide (tests 1–8, 17, 18). 3. iv-5c strikes, network, checkpoint (tests 9–16). 4. iv-5d harness + coverage gate.
