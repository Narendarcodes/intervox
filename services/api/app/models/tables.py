import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    REAL,
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

INTERVIEW_STATUSES = (
    "invited",
    "consented",
    "live",
    "paused",
    "completed",
    "evaluated",
    "failed",
    "abandoned",
    "ended_integrity",
)
SESSION_EVENT_KINDS = (
    "reconnect",
    "disconnect",
    "interrupt",
    "error",
    "strike_tab_hidden",
    "strike_mic_lost",
    "strike_camera_lost",
    "strike_fixed",
    "strike_timeout",
)


def _in(col: str, values: tuple[str, ...]) -> str:
    return f"{col} IN (" + ",".join(f"'{v}'" for v in values) + ")"


class Base(DeclarativeBase):
    pass


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(Text)
    jd: Mapped[str] = mapped_column(Text)
    criteria: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    questions: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    duration_s: Mapped[int] = mapped_column(Integer)
    passcode_hash: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Interview(Base):
    __tablename__ = "interviews"
    __table_args__ = (
        CheckConstraint(
            _in("status", INTERVIEW_STATUSES),
            name="interviews_status_check",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    role_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("roles.id", ondelete="CASCADE"), index=True
    )
    candidate_name: Mapped[str] = mapped_column(Text)
    candidate_email: Mapped[str | None] = mapped_column(Text)
    invite_token: Mapped[str] = mapped_column(Text, unique=True)
    resume_text: Mapped[str | None] = mapped_column(Text)
    consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(Text, server_default="invited")
    state: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    end_reason: Mapped[str | None] = mapped_column(Text)


class Turn(Base):
    __tablename__ = "turns"
    __table_args__ = (
        UniqueConstraint("interview_id", "seq", name="turns_interview_seq_key"),
        CheckConstraint("speaker IN ('agent','candidate')", name="turns_speaker_check"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    interview_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("interviews.id", ondelete="CASCADE"))
    seq: Mapped[int] = mapped_column(Integer)
    speaker: Mapped[str] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    interrupted: Mapped[bool] = mapped_column(Boolean, server_default="false")
    q_index: Mapped[int | None] = mapped_column(Integer)


class TurnMetrics(Base):
    __tablename__ = "turn_metrics"

    turn_id: Mapped[int] = mapped_column(
        ForeignKey("turns.id", ondelete="CASCADE"), primary_key=True
    )
    stt_ms: Mapped[int | None] = mapped_column(Integer)
    llm_ttft_ms: Mapped[int | None] = mapped_column(Integer)
    tts_ttfb_ms: Mapped[int | None] = mapped_column(Integer)
    e2e_ms: Mapped[int | None] = mapped_column(Integer)
    eou_ms: Mapped[int | None] = mapped_column(Integer)
    speech_ms: Mapped[int | None] = mapped_column(Integer)
    words: Mapped[int | None] = mapped_column(Integer)
    stt_confidence: Mapped[float | None] = mapped_column(REAL)


class SessionEvent(Base):
    __tablename__ = "session_events"
    __table_args__ = (
        CheckConstraint(_in("kind", SESSION_EVENT_KINDS), name="session_events_kind_check"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    interview_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(Text)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    detail: Mapped[dict[str, Any] | None] = mapped_column(JSONB)


class EvalJob(Base):
    __tablename__ = "eval_jobs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    interview_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"), unique=True
    )
    status: Mapped[str] = mapped_column(Text, server_default="queued")
    attempts: Mapped[int] = mapped_column(Integer, server_default="0")
    last_error: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Evaluation(Base):
    __tablename__ = "evaluations"

    interview_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"), primary_key=True
    )
    model: Mapped[str] = mapped_column(Text)
    scores: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    summary: Mapped[str | None] = mapped_column(Text)
    flags: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    decision: Mapped[str | None] = mapped_column(Text)
    decision_note: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    scale: Mapped[int] = mapped_column(SmallInteger, server_default="4")
    weighted_score: Mapped[float | None] = mapped_column(REAL)
    assessed_count: Mapped[int | None] = mapped_column(SmallInteger)
    consistency: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    end_reason: Mapped[str | None] = mapped_column(Text)


class InterviewMetrics(Base):
    __tablename__ = "interview_metrics"

    interview_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"), primary_key=True
    )
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    e2e_p50_ms: Mapped[int | None] = mapped_column(Integer)
    e2e_p95_ms: Mapped[int | None] = mapped_column(Integer)
    over_budget_turns: Mapped[int | None] = mapped_column(Integer)
    talk_ratio: Mapped[float | None] = mapped_column(REAL)
    dead_air_count: Mapped[int | None] = mapped_column(Integer)
    dead_air_ms: Mapped[int | None] = mapped_column(Integer)
    interruptions: Mapped[int | None] = mapped_column(Integer)
    reconnects: Mapped[int | None] = mapped_column(Integer)
    strikes: Mapped[int | None] = mapped_column(Integer)
    questions_planned: Mapped[int | None] = mapped_column(Integer)
    questions_asked: Mapped[int | None] = mapped_column(Integer)
    probes_total: Mapped[int | None] = mapped_column(Integer)
    criteria_covered: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    answer_words_avg: Mapped[float | None] = mapped_column(REAL)
    wpm: Mapped[float | None] = mapped_column(REAL)
    time_used_ratio: Mapped[float | None] = mapped_column(REAL)
