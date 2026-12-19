"""Recruiter reads (iv-8a): the interviews list. Every route needs the ADR-006 session."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import require_recruiter
from app.db import get_session
from app.models.tables import Evaluation, Interview, Role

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
