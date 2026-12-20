"""The evaluation pipeline: one interview, end to end (iv-7b, iv-7c).

`evaluate_interview` is the function the worker calls. It reads the interview, scores
it with two blind runs, verifies every quote, and writes one `evaluations` row and one
`interview_metrics` row. Pure modules (`score`, `metrics`, `verify`, `scoring`) hold
the logic; this file only moves rows.

It never invents data: a transcript with no candidate turn writes a row whose criteria
are all "not assessed" and a null weighted score, and the metrics row keeps nulls.
"""

import json
import os
import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.eval.metrics import COLUMNS, build_metrics
from app.eval.score import score_interview

_TURNS = text(
    "select t.seq, t.speaker, t.text, t.q_index, t.interrupted,"
    " t.started_at, t.ended_at, m.e2e_ms, m.words"
    " from turns t left join turn_metrics m on m.turn_id = t.id"
    " where t.interview_id = :id order by t.seq"
)
_INTERVIEW = text(
    "select i.end_reason, i.started_at, i.ended_at, i.state, r.criteria, r.questions,"
    " r.duration_s from interviews i join roles r on r.id = i.role_id where i.id = :id"
)
_EVENTS = text("select kind, detail from session_events where interview_id = :id order by at")


def _ms(at, base) -> int:
    """Milliseconds from the interview start; a missing timestamp is 0, not a guess."""
    if at is None or base is None:
        return 0
    return int((at - base).total_seconds() * 1000)


def criteria_for_eval(criteria) -> list[dict]:
    """Stored role criteria -> the shape the evaluator reads.

    `roles.criteria` is written by POST /roles as `{id, name, weight, anchors}` (what the
    role builder sends), while the evaluator keys on `key`. Translate once here so the
    evaluator never has to know how a role was stored. An entry that already carries a
    `key` is passed through, so both shapes work.
    """
    out = []
    for c in criteria or []:
        key = c.get("key") or c.get("id")
        if not key:
            continue
        out.append(
            {
                "key": key,
                "name": c.get("name") or key,
                "weight": c.get("weight", 1),
                "description": c.get("description", ""),
            }
        )
    return out


async def _load(session: AsyncSession, interview_id: uuid.UUID) -> dict:
    head = (await session.execute(_INTERVIEW, {"id": interview_id})).first()
    if head is None:
        raise LookupError(f"interview {interview_id} not found")
    rows = (await session.execute(_TURNS, {"id": interview_id})).mappings().all()
    events = (await session.execute(_EVENTS, {"id": interview_id})).mappings().all()

    base = head.started_at
    turns, metrics = [], []
    candidate_text: dict[int, str] = {}
    for r in rows:
        start = _ms(r["started_at"], base)
        end = _ms(r["ended_at"], base)
        turns.append(
            {
                "seq": r["seq"],
                "speaker": r["speaker"],
                "text": r["text"],
                "start_ms": start,
                "end_ms": end,
                "interrupted": r["interrupted"],
                "q_index": r["q_index"],
            }
        )
        if r["e2e_ms"] is not None or r["words"] is not None:
            metrics.append({"seq": r["seq"], "e2e_ms": r["e2e_ms"], "words": r["words"]})
        if r["speaker"] == "candidate" and (r["text"] or "").strip():
            candidate_text[r["seq"]] = r["text"]

    active_ms = max((t["end_ms"] for t in turns), default=0)
    return {
        "end_reason": head.end_reason or "completed",
        "state": head.state or {},
        "criteria": criteria_for_eval(head.criteria),
        "questions": head.questions or [],
        "duration_s": head.duration_s or 900,
        "turns": turns,
        "turn_metrics": metrics,
        "events": [{"kind": e["kind"], "detail": e["detail"]} for e in events],
        "candidate_text": candidate_text,
        "active_ms": active_ms,
    }


async def evaluate_interview(session: AsyncSession, interview_id: uuid.UUID, *, call=None) -> dict:
    """Score one interview and persist it. Returns what was written."""
    from app.eval.score import mistral_call

    data = await _load(session, interview_id)
    if call is None:
        api_key = os.environ.get("LLM_API_KEY", "")
        model = os.environ.get("LLM_EVAL_MODEL", "mistral-large-latest")
        if not api_key:
            raise RuntimeError("LLM_API_KEY is not set")
        call = mistral_call(api_key, model)

    result = score_interview(
        data["criteria"],
        data["candidate_text"],
        call=call,
        end_reason=data["end_reason"],
        model=os.environ.get("LLM_EVAL_MODEL", "mistral-large-latest"),
    )

    await session.execute(
        text(
            "insert into evaluations (interview_id, model, scores, summary, flags,"
            " scale, weighted_score, assessed_count, consistency, end_reason)"
            " values (:id, :model, cast(:scores as jsonb), :summary, cast(:flags as jsonb),"
            " 4, :ws, :ac, cast(:cons as jsonb), :er)"
            " on conflict (interview_id) do update set model = excluded.model,"
            " scores = excluded.scores, summary = excluded.summary, flags = excluded.flags,"
            " weighted_score = excluded.weighted_score, assessed_count = excluded.assessed_count,"
            " consistency = excluded.consistency, end_reason = excluded.end_reason"
        ),
        {
            "id": interview_id,
            "model": result["model"],
            "scores": json.dumps(result["scores"]),
            "summary": result["summary"],
            "flags": json.dumps(result["flags"]),
            "ws": result["weighted_score"],
            "ac": result["assessed_count"],
            "cons": json.dumps(result["consistency"]),
            "er": result["end_reason"],
        },
    )

    m = build_metrics(
        turns=data["turns"],
        turn_metrics=data["turn_metrics"],
        events=data["events"],
        state=data["state"],
        questions_planned=len(data["questions"]),
        duration_s=data["duration_s"],
        active_ms=data["active_ms"],
    )
    cols = ", ".join(COLUMNS)
    vals = ", ".join(f":{c}" for c in COLUMNS)
    updates = ", ".join(f"{c} = excluded.{c}" for c in COLUMNS)
    await session.execute(
        text(
            f"insert into interview_metrics (interview_id, {cols}) values (:id, {vals})"
            f" on conflict (interview_id) do update set {updates}, computed_at = now()"
        ),
        {"id": interview_id, **m},
    )
    await session.commit()
    return {"evaluation": result, "metrics": m}
