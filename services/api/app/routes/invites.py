"""Candidate access (ADR-004): invite, public metadata, consent + resume, join."""

import os
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import resume
from app.auth import require_recruiter
from app.db import get_session
from app.livekit import Dispatcher, get_dispatcher, room_token
from app.models.tables import Interview, Role

router = APIRouter()
Session = Annotated[AsyncSession, Depends(get_session)]

INVITE_TTL = timedelta(days=int(os.environ.get("INVITE_TTL_DAYS", "7")))
USED = {"completed", "evaluated", "failed", "abandoned", "ended_integrity"}
RULES = (
    "Stay on this tab with your camera and microphone on for the whole interview. "
    "Leaving the tab, or your camera or microphone stopping unexpectedly, is recorded."
)


class InviteIn(BaseModel):
    candidate_name: str
    candidate_email: str | None = None


async def _open(db: AsyncSession, token: str, lock: bool = False) -> tuple[Interview, Role]:
    stmt = select(Interview, Role).join(Role).where(Interview.invite_token == token)
    row = (await db.execute(stmt.with_for_update(of=Interview) if lock else stmt)).first()
    if row is None:
        raise HTTPException(404, "This invite link is not valid.")
    iv, role = row
    expires = datetime.fromisoformat((iv.state or {}).get("invite_expires_at", "9999-01-01"))
    if iv.status in USED or expires.replace(tzinfo=expires.tzinfo or UTC) < datetime.now(UTC):
        raise HTTPException(410, "This invite link has already been used or has expired.")
    return iv, role


def _new_invite(
    role_id: uuid.UUID, name: str, email: str | None, expires: str
) -> tuple[Interview, str]:
    token = secrets.token_urlsafe(24)  # 192 bits (A-6.1)
    return (
        Interview(
            role_id=role_id,
            candidate_name=name,
            candidate_email=email,
            invite_token=token,
            state={"invite_expires_at": expires},
        ),
        token,
    )


def _origin() -> str:
    return os.environ.get("WEB_ORIGIN", "http://localhost:3000").rstrip("/")


@router.post("/roles/{role_id}/invites", status_code=201, dependencies=[Depends(require_recruiter)])
async def create_invite(role_id: uuid.UUID, body: InviteIn, db: Session) -> dict[str, str]:
    if await db.get(Role, role_id) is None:
        raise HTTPException(404, "Role not found.")
    expires = (datetime.now(UTC) + INVITE_TTL).isoformat()
    iv, token = _new_invite(role_id, body.candidate_name, body.candidate_email, expires)
    db.add(iv)
    await db.commit()
    return {"token": token, "url": f"{_origin()}/i/{token}", "expires_at": expires}


MAX_BULK = 200


class BulkIn(BaseModel):
    candidates: list[InviteIn] = Field(min_length=1, max_length=MAX_BULK)


@router.post(
    "/roles/{role_id}/invites/bulk", status_code=201, dependencies=[Depends(require_recruiter)]
)
async def create_invites_bulk(role_id: uuid.UUID, body: BulkIn, db: Session) -> dict:
    """One invite per candidate. A bad row is reported in `failed`, never dropped silently."""
    if await db.get(Role, role_id) is None:
        raise HTTPException(404, "Role not found.")
    expires = (datetime.now(UTC) + INVITE_TTL).isoformat()
    origin = _origin()
    invites, failed, seen = [], [], set()
    for row in body.candidates:
        name = (row.candidate_name or "").strip()
        email = (row.candidate_email or "").strip().lower() or None
        if not name:
            failed.append({"candidate_email": email, "reason": "A name is required."})
            continue
        if email and email in seen:
            failed.append({"candidate_email": email, "reason": "Duplicate email in this list."})
            continue
        if email:
            seen.add(email)
        iv, token = _new_invite(role_id, name, email, expires)
        db.add(iv)
        invites.append(
            {
                "candidate_name": name,
                "candidate_email": email,
                "token": token,
                "url": f"{origin}/i/{token}",
                "expires_at": expires,
            }
        )
    await db.commit()
    return {"invites": invites, "failed": failed, "expires_at": expires}


@router.get("/i/{token}")
async def get_invite(token: str, db: Session) -> dict:
    iv, role = await _open(db, token)
    return {
        "role_title": role.title,
        "duration_s": role.duration_s,
        "candidate_name": iv.candidate_name,
        "status": iv.status,
        "consented": iv.consent_at is not None,
        "rules": RULES,
    }


@router.post("/i/{token}/consent")
async def consent(
    token: str,
    db: Session,
    agreed: Annotated[bool, Form()],
    resume_file: Annotated[UploadFile | None, File(alias="resume")] = None,
) -> dict[str, bool]:
    if not agreed:
        raise HTTPException(422, "Consent is required to continue.")
    iv, _ = await _open(db, token, lock=True)
    if resume_file is not None:
        data = await resume_file.read(resume.MAX_BYTES + 1)
        if resume_file.content_type != "application/pdf":
            raise HTTPException(415, "Resume must be a PDF.")
        text = await run_in_threadpool(resume.extract, data)
        iv.resume_text = resume.strip_identity(text, iv.candidate_name)  # raw file not kept
    iv.consent_at = iv.consent_at or datetime.now(UTC)
    if iv.status == "invited":
        iv.status = "consented"
    await db.commit()
    return {"consented": True}


@router.post("/i/{token}/join")
async def join(
    token: str, db: Session, dispatcher: Annotated[Dispatcher, Depends(get_dispatcher)]
) -> dict[str, str]:
    iv, role = await _open(db, token, lock=True)
    if iv.consent_at is None:
        raise HTTPException(409, "Please agree to the interview terms first.")  # M1
    state = dict(iv.state or {})
    room = state.get("room") or f"iv-{iv.id}"
    present = getattr(dispatcher, "agent_present", None)
    stale = bool(state.get("dispatched_at")) and present is not None and not await present(room)
    if not state.get("dispatched_at") or stale:  # A-6.4: one dispatch per interview, again only if Vox is gone
        await dispatcher.dispatch(room, {"interview_id": str(iv.id), "role_id": str(role.id)})
        state.update(room=room, dispatched_at=datetime.now(UTC).isoformat())
        iv.state = state
        await db.commit()
    return {
        "livekit_url": os.environ["LIVEKIT_URL"],
        "token": room_token(room, f"candidate-{iv.id}"),
        "room": room,
    }
