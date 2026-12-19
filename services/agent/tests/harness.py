"""Fake-candidate harness (iv-5 §8): drives the pure engine with a fake clock."""

from dataclasses import dataclass, field

from agent import engine as e


@dataclass
class Trace:
    actions: list = field(default_factory=list)
    state: object = None

    def of(self, cls):
        return [a for a in self.actions if isinstance(a, cls)]

    def says(self, kind=None):
        return [a for a in self.of(e.Say) if kind in (None, a.kind)]

    @property
    def finish(self):
        f = self.of(e.Finish)
        return f[-1].reason if f else None


def run(plan, planner=(), events=(), speech_ms=2000, answer_ms=5000, decide_ms=500,
        until_ms=3_000_000):
    """events: (at_ms, Event). planner: Decided/DecideFailed list (then 'next').
    The candidate answers answer_ms after each listening starts (None = never)."""
    planner = list(planner)
    st, tr = e.start(plan), Trace()
    queue = sorted(events, key=lambda x: x[0]) + [(0, e.CandidateJoined())]
    speech_at = answer_at = decide_at = None
    seq = 0
    for t in range(0, until_ms + 1, 1000):
        due = sorted((x for x in queue if x[0] <= t), key=lambda x: x[0])
        queue = [x for x in queue if x[0] > t]
        for at, ev in ((speech_at, e.SpeechDone()), (answer_at, None), (decide_at, None)):
            if at is not None and at <= t:
                due.append((at, ev))
        if speech_at is not None and speech_at <= t:
            speech_at = None
        if answer_at is not None and answer_at <= t:
            answer_at, seq = None, seq + 1
            due[-1] = (t, e.AnswerEnded(seq, "answer words here", 3))
        if decide_at is not None and decide_at <= t:
            decide_at = None
            due.append((t, planner.pop(0) if planner else e.Decided("next")))
        due = [d for d in due if d[1] is not None]
        for _, ev in due + [(t, e.Tick())]:
            before = st.phase
            st, acts = e.step(plan, st, ev, t)
            tr.actions += acts
            for a in acts:
                if isinstance(a, e.Say):
                    speech_at = t + speech_ms
                elif isinstance(a, e.StopSpeech):
                    speech_at = None
                elif isinstance(a, e.CallDecide):
                    decide_at = t + decide_ms
            if st.phase == "listening" and before != "listening" and answer_ms is not None:
                answer_at = t + answer_ms
            if st.phase != "listening":
                answer_at = None
        if st.phase in e.TERMINAL:
            break
    tr.state = st
    return tr
