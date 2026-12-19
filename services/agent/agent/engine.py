"""Pure interview engine (iv-5, ADR-001). No I/O, no clock: the caller passes now_ms."""

import copy
from dataclasses import asdict, dataclass, field

ACTIVE = {"waiting", "greeting", "asking", "listening", "deciding", "closing"}
TERMINAL = {"completed", "ended_integrity", "abandoned"}
CLOCKED = {"greeting", "asking", "listening", "deciding"}  # phases whose time counts
ACKS = ("Got it.", "Thanks.", "Okay.", "I see.", "Understood.")
GREETING = "Hi, I'm Vox. I'll ask a few questions; answer in your own words."
GOODBYE = "That's all from me. Thank you for your time."


@dataclass(frozen=True)
class Question:
    id: str
    text: str
    criteria: tuple[str, ...] = ()
    weight: float = 1.0


@dataclass(frozen=True)
class Plan:
    questions: tuple[Question, ...]
    duration_s: int = 900
    max_probes: int = 2
    strike_window_s: int = 10
    max_strikes: int = 3
    rejoin_window_s: int = 600
    hard_end_ratio: float = 1.10


# Events (input)
@dataclass(frozen=True)
class CandidateJoined: ...


@dataclass(frozen=True)
class SpeechDone: ...


@dataclass(frozen=True)
class BargeIn: ...


@dataclass(frozen=True)
class AnswerEnded:
    turn_seq: int
    text: str = ""
    words: int = 0


@dataclass(frozen=True)
class Decided:
    action: str  # probe | next | close
    followup: str = ""
    covered_criteria: tuple[str, ...] = ()
    answer_quality: str = "shallow"  # none | shallow | solid


@dataclass(frozen=True)
class DecideFailed:
    error: str = ""


@dataclass(frozen=True)
class RepeatRequested: ...


@dataclass(frozen=True)
class EndRequested: ...


@dataclass(frozen=True)
class Tick: ...


# Actions (output)
@dataclass(frozen=True)
class Say:
    kind: str  # greeting|question|probe|ack|repeat|welcome_back|goodbye
    text: str
    q_index: int


@dataclass(frozen=True)
class StopSpeech: ...


@dataclass(frozen=True)
class SetAgentState:
    state: str


@dataclass(frozen=True)
class CallDecide:
    q_index: int
    answer_turn_seqs: tuple[int, ...]
    probes_left: int
    over_budget: bool


@dataclass(frozen=True)
class MarkInterrupted: ...


@dataclass(frozen=True)
class LogEvent:
    kind: str
    detail: str = ""


@dataclass(frozen=True)
class Checkpoint:
    data: dict


@dataclass(frozen=True)
class Finish:
    reason: str  # completed | ended_by_candidate | ended_integrity | abandoned


@dataclass
class State:
    phase: str = "waiting"
    q_index: int = 0
    probes_used: list = field(default_factory=list)
    asked: list = field(default_factory=list)
    last_prompt: str = ""
    answer_turn_seqs: list = field(default_factory=list)
    active_ms: int = 0
    q_active_ms: int = 0
    covered_criteria: list = field(default_factory=list)
    closing_pending: bool = False
    end_reason: str | None = None
    ack_i: int = 0
    last_ms: int | None = None  # not checkpointed


def start(plan: Plan) -> State:
    return State(probes_used=[0] * len(plan.questions))


def question_budget_s(plan: Plan, i: int) -> float:
    return plan.duration_s * plan.questions[i].weight / sum(q.weight for q in plan.questions)


def to_checkpoint(st: State) -> dict:
    d = asdict(st)
    del d["last_ms"]
    return {"v": 1, **d}


def step(plan: Plan, state: State, event, now_ms: int):
    if state.phase in TERMINAL:
        return state, []
    st, out = copy.deepcopy(state), []
    limit = int(plan.duration_s * 1000 * plan.hard_end_ratio)
    if st.last_ms is not None and st.phase in CLOCKED:
        dt = max(0, now_ms - st.last_ms)
        st.q_active_ms += dt
        st.active_ms = min(st.active_ms + dt, limit)
    st.last_ms = now_ms
    _handle(plan, st, event, out)
    if st.phase in CLOCKED and st.active_ms >= limit:
        out.append(StopSpeech())
        _close(st, out)
    elif st.phase in ("asking", "deciding") and st.active_ms >= plan.duration_s * 1000:
        if st.phase == "asking":
            out.append(StopSpeech())
        _close(st, out)
    if out:
        out.append(Checkpoint(to_checkpoint(st)))
    return st, out


def _handle(plan, st, ev, out):
    p = st.phase
    if isinstance(ev, CandidateJoined) and p == "waiting":
        st.phase = "greeting"
        out += [Say("greeting", GREETING, 0), SetAgentState("greeting")]
    elif isinstance(ev, SpeechDone) and p == "greeting":
        _ask(plan, st, out, 0)
    elif isinstance(ev, SpeechDone) and p == "asking":
        st.phase = "listening"
        out.append(SetAgentState("listening"))
    elif isinstance(ev, SpeechDone) and p == "closing":
        st.phase = "completed"
        out.append(Finish(st.end_reason or "completed"))
    elif isinstance(ev, AnswerEnded) and p == "listening":
        st.answer_turn_seqs.append(ev.turn_seq)
        if st.closing_pending or st.active_ms >= plan.duration_s * 1000:
            _close(st, out)
            return
        st.phase = "deciding"
        q = st.q_index
        out += [
            Say("ack", ACKS[st.ack_i % len(ACKS)], q),
            SetAgentState("thinking"),
            CallDecide(
                q,
                tuple(st.answer_turn_seqs),
                plan.max_probes - st.probes_used[q],
                st.q_active_ms >= question_budget_s(plan, q) * 1000,
            ),
        ]
        st.ack_i += 1
    elif isinstance(ev, Decided | DecideFailed) and p == "deciding":
        action = ev.action if isinstance(ev, Decided) else "next"
        if isinstance(ev, Decided):
            new = [c for c in ev.covered_criteria if c not in st.covered_criteria]
            st.covered_criteria += new
            if action == "probe" and _may_probe(plan, st, ev):
                st.probes_used[st.q_index] += 1
                _ask(plan, st, out, st.q_index, "probe", ev.followup)
                return
            if action == "probe":
                action = "next"
        if action == "next" and st.q_index + 1 < len(plan.questions):
            _ask(plan, st, out, st.q_index + 1)
        else:
            _close(st, out)
    elif isinstance(ev, BargeIn) and p in ("asking", "greeting"):
        st.phase = "listening"
        out += [
            StopSpeech(),
            MarkInterrupted(),
            SetAgentState("interrupted"),
            SetAgentState("listening"),
            LogEvent("interrupt"),
        ]
    elif isinstance(ev, RepeatRequested) and p in ("asking", "listening"):
        if p == "asking":
            out.append(StopSpeech())
        st.phase = "asking"
        out += [Say("repeat", st.last_prompt, st.q_index), SetAgentState("speaking")]
    elif isinstance(ev, EndRequested) and p in ACTIVE - {"closing", "waiting"}:
        st.end_reason = "ended_by_candidate"
        out.append(StopSpeech())
        _close(st, out)
    elif isinstance(ev, Tick) and p == "listening" and st.active_ms >= plan.duration_s * 1000:
        st.closing_pending = True


def _may_probe(plan, st, d):
    q = plan.questions[st.q_index]
    uncovered = any(c not in st.covered_criteria for c in q.criteria)
    return (
        st.probes_used[st.q_index] < plan.max_probes
        and st.q_active_ms < question_budget_s(plan, st.q_index) * 1000
        and st.active_ms < plan.duration_s * 1000
        and (d.answer_quality != "solid" or uncovered)
    )


def _ask(plan, st, out, i, kind="question", text=None):
    if kind == "question":
        st.q_active_ms, st.answer_turn_seqs = 0, []
        text = plan.questions[i].text
    st.q_index, st.last_prompt, st.phase = i, text, "asking"
    st.asked.append({"q_index": i, "kind": kind})
    out += [Say(kind, text, i), SetAgentState("speaking")]


def _close(st, out):
    st.phase, st.closing_pending = "closing", False
    out += [Say("goodbye", GOODBYE, st.q_index), SetAgentState("goodbye")]
