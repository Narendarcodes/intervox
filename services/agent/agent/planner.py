"""decide(): schema-checked planner output, one retry, DecideFailed on timeout (AC-4.6, A-4.1/4.2).

`call(messages) -> str` is the LLM port (llm.mistral_call live, fakes in tests).
"""

import asyncio
import json

from agent import engine as e
from agent.prompts import planner_messages

KEYS = {"action", "followup", "covered_criteria", "answer_quality"}
ACTIONS = {"probe", "next", "close"}
QUALITIES = {"none", "shallow", "solid"}


class InvalidPlan(ValueError):
    pass


def parse(raw: str, criteria, probes_left: int) -> e.Decided:
    try:
        d = json.loads(raw)
    except (TypeError, ValueError) as exc:
        raise InvalidPlan("not json") from exc
    if not isinstance(d, dict) or set(d) != KEYS:
        raise InvalidPlan("keys")
    act, fu, cov, qual = d["action"], d["followup"], d["covered_criteria"], d["answer_quality"]
    if act not in ACTIONS or qual not in QUALITIES or not isinstance(fu, str):
        raise InvalidPlan("enum")
    if not isinstance(cov, list) or not set(cov) <= set(criteria):
        raise InvalidPlan("criteria")
    if act == "probe" and (not fu.strip() or len(fu.split()) > 20):
        raise InvalidPlan("followup")
    if act == "probe" and probes_left <= 0:
        act, fu = "next", ""
    return e.Decided(act, fu.strip() if act == "probe" else "", tuple(cov), qual)


class Planner:
    """Also holds the close guard: `close` needs answer_quality=none twice in a row, at any
    question; otherwise it becomes `next`. The candidate ends early with End, not by voice."""

    def __init__(self, call, n_questions: int, timeout_s: float = 3.0):
        self.call, self.n, self.timeout_s = call, n_questions, timeout_s
        self.resume = ""
        self._asked: dict[int, list[str]] = {}
        self._nones = 0

    async def decide(self, *, question, criteria, answers, probes_left, over_budget, q_index=0):
        asked = [question, *self._asked.get(q_index, [])]
        msgs = planner_messages(
            question, criteria, answers, probes_left, over_budget, self.resume, asked
        )
        try:
            d = await asyncio.wait_for(self._two_tries(msgs, criteria, probes_left), self.timeout_s)
        except TimeoutError:
            return e.DecideFailed("timeout")
        except InvalidPlan as exc:
            return e.DecideFailed(f"invalid:{exc}")
        self._nones = self._nones + 1 if d.answer_quality == "none" else 0
        if d.action == "probe":
            self._asked.setdefault(q_index, []).append(d.followup)
        if d.action == "close" and self._nones < 2:
            d = e.Decided("next", "", d.covered_criteria, d.answer_quality)
        return d

    async def _two_tries(self, msgs, criteria, probes_left):
        try:
            return parse(await self.call(msgs), criteria, probes_left)
        except InvalidPlan:
            return parse(await self.call(msgs), criteria, probes_left)
