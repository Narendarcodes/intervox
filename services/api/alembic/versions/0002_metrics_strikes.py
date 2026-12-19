"""metrics, strikes, evaluation columns (iv-2b)

Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_STATUSES = "'invited','consented','live','paused','completed','evaluated','failed','abandoned'"
NEW_STATUSES = OLD_STATUSES + ",'ended_integrity'"
EVENT_KINDS = (
    "'reconnect','disconnect','interrupt','error','strike_tab_hidden','strike_mic_lost',"
    "'strike_camera_lost','strike_fixed','strike_timeout'"
)


def upgrade() -> None:
    op.add_column("turn_metrics", sa.Column("eou_ms", sa.Integer(), nullable=True))
    op.add_column("turn_metrics", sa.Column("speech_ms", sa.Integer(), nullable=True))
    op.add_column("turn_metrics", sa.Column("words", sa.Integer(), nullable=True))
    op.add_column("turn_metrics", sa.Column("stt_confidence", sa.REAL(), nullable=True))

    op.create_table(
        "interview_metrics",
        sa.Column("interview_id", sa.UUID(), nullable=False),
        sa.Column(
            "computed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("e2e_p50_ms", sa.Integer(), nullable=True),
        sa.Column("e2e_p95_ms", sa.Integer(), nullable=True),
        sa.Column("over_budget_turns", sa.Integer(), nullable=True),
        sa.Column("talk_ratio", sa.REAL(), nullable=True),
        sa.Column("dead_air_count", sa.Integer(), nullable=True),
        sa.Column("dead_air_ms", sa.Integer(), nullable=True),
        sa.Column("interruptions", sa.Integer(), nullable=True),
        sa.Column("reconnects", sa.Integer(), nullable=True),
        sa.Column("strikes", sa.Integer(), nullable=True),
        sa.Column("questions_planned", sa.Integer(), nullable=True),
        sa.Column("questions_asked", sa.Integer(), nullable=True),
        sa.Column("probes_total", sa.Integer(), nullable=True),
        sa.Column("criteria_covered", postgresql.ARRAY(sa.Text()), nullable=True),
        sa.Column("answer_words_avg", sa.REAL(), nullable=True),
        sa.Column("wpm", sa.REAL(), nullable=True),
        sa.Column("time_used_ratio", sa.REAL(), nullable=True),
        sa.ForeignKeyConstraint(["interview_id"], ["interviews.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("interview_id"),
    )

    op.add_column(
        "evaluations", sa.Column("scale", sa.SmallInteger(), server_default="4", nullable=False)
    )
    op.add_column("evaluations", sa.Column("weighted_score", sa.REAL(), nullable=True))
    op.add_column("evaluations", sa.Column("assessed_count", sa.SmallInteger(), nullable=True))
    op.add_column(
        "evaluations",
        sa.Column("consistency", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column("evaluations", sa.Column("end_reason", sa.Text(), nullable=True))

    op.add_column("interviews", sa.Column("end_reason", sa.Text(), nullable=True))
    op.drop_constraint("interviews_status_check", "interviews", type_="check")
    op.create_check_constraint(
        "interviews_status_check", "interviews", f"status IN ({NEW_STATUSES})"
    )
    op.create_check_constraint(
        "session_events_kind_check", "session_events", f"kind IN ({EVENT_KINDS})"
    )


def downgrade() -> None:
    op.drop_constraint("session_events_kind_check", "session_events", type_="check")
    op.drop_constraint("interviews_status_check", "interviews", type_="check")
    op.create_check_constraint(
        "interviews_status_check", "interviews", f"status IN ({OLD_STATUSES})"
    )
    op.drop_column("interviews", "end_reason")
    for col in ("end_reason", "consistency", "assessed_count", "weighted_score", "scale"):
        op.drop_column("evaluations", col)
    op.drop_table("interview_metrics")
    for col in ("stt_confidence", "words", "speech_ms", "eou_ms"):
        op.drop_column("turn_metrics", col)
