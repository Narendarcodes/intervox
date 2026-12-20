"""Recruiter routes (iv-8a, iv-8b): interviews list and detail, roles. Every route needs the ADR-006 session."""

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StringConstraints, model_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import require_recruiter
from app.db import get_session
from app.models.tables import (
    Evaluation,
    Interview,
    InterviewMetrics,
    Role,
    SessionEvent,
    Turn,
    TurnMetrics,
)

router = APIRouter(dependencies=[Depends(require_recruiter)])
Session = Annotated[AsyncSession, Depends(get_session)]


def _iso(d) -> str | None:
    return d.isoformat() if d else None


@router.get("/interviews")
async def list_interviews(db: Session) -> dict[str, list[dict]]:
    stmt = (
        select(Interview, Role, Evaluation)
        .join(Role)
        .outerjoin(Evaluation, Evaluation.interview_id == Interview.id)
        .order_by(Interview.started_at.desc().nulls_first(), Interview.candidate_name)
    )
    rows = []
    for iv, role, ev in (await db.execute(stmt)).all():
        dur = (
            (iv.ended_at - iv.started_at).total_seconds() if iv.started_at and iv.ended_at else None
        )
        rows.append(
            {
                "id": str(iv.id),
                "candidate_name": iv.candidate_name,
                "candidate_email": iv.candidate_email,
                "role_id": str(role.id),
                "role_title": role.title,
                "status": iv.status,
                "end_reason": iv.end_reason,
                "started_at": _iso(iv.started_at),
                "ended_at": _iso(iv.ended_at),
                "duration_s": dur,
                "invite_expires_at": (iv.state or {}).get("invite_expires_at"),
                "criteria_count": len(role.criteria or []),
                "weighted_score": ev.weighted_score if ev else None,
                "assessed_count": ev.assessed_count if ev else None,
                "decision": ev.decision if ev else None,
            }
        )
    return {"interviews": rows}


# --- iv-8b: roles and the interview detail ---------------------------------------------

Id = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
Text_ = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20000)]


class CriterionIn(BaseModel):
    id: Id
    name: Text_
    description: str = Field(default="", max_length=500)
    weight: float = Field(gt=0, le=10)
    anchors: list[str] = Field(default_factory=list, max_length=4)  # PRD: 1 to 4 anchors


class QuestionIn(BaseModel):
    id: Id
    text: Text_
    criteria: list[str] = Field(default_factory=list)
    weight: float = Field(default=1.0, gt=0, le=10)


class RoleIn(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    jd: Text_
    criteria: list[CriterionIn] = Field(min_length=3, max_length=5)  # PRD: 3 to 5 criteria
    questions: list[QuestionIn] = Field(min_length=1, max_length=20)
    duration_s: int = Field(ge=300, le=3600)

    @model_validator(mode="after")
    def _ids(self) -> "RoleIn":
        crit = [c.id for c in self.criteria]
        if len(set(crit)) != len(crit):
            raise ValueError("Criteria need distinct ids.")
        qids = [q.id for q in self.questions]
        if len(set(qids)) != len(qids):
            raise ValueError("Questions need distinct ids.")
        for q in self.questions:
            if not set(q.criteria) <= set(crit):
                raise ValueError(f"Question {q.id} names an unknown criterion.")
        return self


def _role(r: Role) -> dict:
    return {
        "id": str(r.id),
        "title": r.title,
        "jd": r.jd,
        "criteria": r.criteria,
        "questions": r.questions,
        "duration_s": r.duration_s,
        "created_at": _iso(r.created_at),
    }


@router.post("/roles", status_code=201)
async def create_role(body: RoleIn, db: Session) -> dict:
    role = Role(**body.model_dump())
    db.add(role)
    await db.commit()
    await db.refresh(role)
    return _role(role)


@router.get("/roles")
async def list_roles(db: Session) -> dict[str, list[dict]]:
    roles = (await db.execute(select(Role).order_by(Role.created_at.desc()))).scalars()
    return {"roles": [_role(r) for r in roles]}


async def _get_role(db: Session, role_id: uuid.UUID) -> Role:
    role = (await db.execute(select(Role).where(Role.id == role_id))).scalar_one_or_none()
    if role is None:
        raise HTTPException(404, "Role not found.")
    return role


@router.get("/roles/{role_id}")
async def get_role(role_id: uuid.UUID, db: Session) -> dict:
    return _role(await _get_role(db, role_id))


@router.put("/roles/{role_id}")
async def update_role(role_id: uuid.UUID, body: RoleIn, db: Session) -> dict:
    """Full edit, any time (owner decision, ADR-6). Interviews that already started keep
    the plan they loaded; everyone not yet started gets the new questions."""
    role = await _get_role(db, role_id)
    for field, value in body.model_dump().items():
        setattr(role, field, value)
    await db.commit()
    await db.refresh(role)
    return _role(role)


@router.delete("/roles/{role_id}", status_code=204)
async def delete_role(role_id: uuid.UUID, db: Session) -> None:
    """Refused while any interview (invite included) references the role: the FK cascades,
    so deleting would wipe those interviews, their turns and their scorecards."""
    role = await _get_role(db, role_id)
    used = (
        await db.execute(select(Interview.id).where(Interview.role_id == role.id).limit(1))
    ).scalar_one_or_none()
    if used is not None:
        raise HTTPException(409, "This role has interviews and cannot be deleted.")
    await db.delete(role)
    await db.commit()


@router.get("/interviews/{interview_id}")
async def interview_detail(interview_id: uuid.UUID, db: Session) -> dict:
    row = (
        await db.execute(
            select(Interview, Role, Evaluation)
            .join(Role)
            .outerjoin(Evaluation, Evaluation.interview_id == Interview.id)
            .where(Interview.id == interview_id)
        )
    ).first()
    if row is None:
        raise HTTPException(404, "Interview not found.")
    iv, role, ev = row
    turns = (
        await db.execute(
            select(Turn, TurnMetrics)
            .outerjoin(TurnMetrics, TurnMetrics.turn_id == Turn.id)
            .where(Turn.interview_id == iv.id)
            .order_by(Turn.seq)
        )
    ).all()
    events = (
        (
            await db.execute(
                select(SessionEvent)
                .where(SessionEvent.interview_id == iv.id)
                .order_by(SessionEvent.at, SessionEvent.id)
            )
        )
        .scalars()
        .all()
    )
    dur = (iv.ended_at - iv.started_at).total_seconds() if iv.started_at and iv.ended_at else None
    return {
        "interview": {
            "id": str(iv.id),
            "candidate_name": iv.candidate_name,
            "candidate_email": iv.candidate_email,
            "status": iv.status,
            "end_reason": iv.end_reason,
            "started_at": _iso(iv.started_at),
            "ended_at": _iso(iv.ended_at),
            "duration_s": dur,
            "role_id": str(role.id),
            "role_title": role.title,
            "planned_s": role.duration_s,
            "criteria": role.criteria,
        },
        "turns": [
            {
                "seq": t.seq,
                "speaker": t.speaker,
                "text": t.text,
                "q_index": t.q_index,
                "interrupted": t.interrupted,
                "started_at": _iso(t.started_at),
                "ended_at": _iso(t.ended_at),
                "metrics": {k: getattr(m, k) for k in METRIC_KEYS} if m else None,
            }
            for t, m in turns
        ],
        "session_events": [{"kind": e.kind, "at": _iso(e.at), "detail": e.detail} for e in events],
        "strikes": sum(e.kind.startswith("strike_") and e.kind not in NOT_STRIKES for e in events),
        "evaluation": None
        if ev is None
        else {
            "weighted_score": ev.weighted_score,
            "assessed_count": ev.assessed_count,
            "scores": ev.scores,
            "summary": ev.summary,
            "flags": ev.flags,
            "consistency": ev.consistency,
            "decision": ev.decision,
            "decision_note": ev.decision_note,
            "decided_at": _iso(ev.decided_at),
        },
    }


# --- iv-8d: the human decision and the ops metrics -------------------------------------

DECISIONS = ("advance", "hold", "reject")


class DecisionIn(BaseModel):
    decision: Literal["advance", "hold", "reject"]
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] = ""


@router.post("/interviews/{interview_id}/decision", status_code=201)
async def save_decision(interview_id: uuid.UUID, body: DecisionIn, db: Session) -> dict:
    """The human decision. Saved once; a second save is 409 (AC-8.4).

    The score never moves here: a decision records what the recruiter chose, it does not
    alter the evaluation.
    """
    ev = (
        await db.execute(select(Evaluation).where(Evaluation.interview_id == interview_id))
    ).scalar_one_or_none()
    if ev is None:
        raise HTTPException(404, "Interview not found or not evaluated yet.")
    if ev.decision is not None:
        raise HTTPException(409, "A decision has already been recorded for this interview.")

    ev.decision = body.decision
    ev.decision_note = body.note or None
    ev.decided_at = func.now()
    await db.commit()
    await db.refresh(ev)
    return {
        "decision": ev.decision,
        "decision_note": ev.decision_note,
        "decided_at": _iso(ev.decided_at),
    }


@router.get("/interviews/{interview_id}/metrics")
async def interview_metrics(interview_id: uuid.UUID, db: Session) -> dict:
    """Ops metrics for one interview (AC-8.5). 404 until the evaluator has computed them."""
    iv = (
        await db.execute(select(Interview.id).where(Interview.id == interview_id))
    ).scalar_one_or_none()
    if iv is None:
        raise HTTPException(404, "Interview not found.")
    m = (
        await db.execute(
            select(InterviewMetrics).where(InterviewMetrics.interview_id == interview_id)
        )
    ).scalar_one_or_none()
    if m is None:
        raise HTTPException(404, "Metrics are not ready for this interview yet.")
    return {
        "computed_at": _iso(m.computed_at),
        **{k: getattr(m, k) for k in METRIC_COLUMNS},
    }


METRIC_KEYS = (
    "stt_ms", "llm_ttft_ms", "tts_ttfb_ms", "e2e_ms", "eou_ms", "speech_ms", "words",
    "stt_confidence",
)  # fmt: skip
NOT_STRIKES = {"strike_fixed", "strike_timeout"}
METRIC_COLUMNS = (
    "e2e_p50_ms", "e2e_p95_ms", "over_budget_turns", "talk_ratio", "dead_air_count",
    "dead_air_ms", "interruptions", "reconnects", "strikes", "questions_planned",
    "questions_asked", "probes_total", "criteria_covered", "answer_words_avg", "wpm",
    "time_used_ratio",
)  # fmt: skip
