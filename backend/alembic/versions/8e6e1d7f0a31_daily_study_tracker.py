"""Extend study sessions for daily tracking and timer idempotency.

Revision ID: 8e6e1d7f0a31
Revises: 10bf0548e694
Create Date: 2026-11-27
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8e6e1d7f0a31"
down_revision: Union[str, None] = "10bf0548e694"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("study_sessions") as batch_op:
        batch_op.add_column(sa.Column("title", sa.String(length=200), nullable=True))
        batch_op.add_column(sa.Column("start_time", sa.Time(), nullable=True))
        batch_op.add_column(sa.Column("end_time", sa.Time(), nullable=True))
        batch_op.add_column(sa.Column("difficulty", sa.String(length=10), nullable=True))
        batch_op.add_column(sa.Column("productivity", sa.SmallInteger(), nullable=True))
        batch_op.add_column(sa.Column("idempotency_key", sa.Uuid(), nullable=True))
        batch_op.drop_constraint(
            "ck_study_sessions_activity_type", type_="check"
        )
        batch_op.create_check_constraint(
            "ck_study_sessions_activity_type",
            "activity_type IN ('theory', 'practical_coding', 'exercises', "
            "'projects', 'revision', 'interview_preparation', 'research', 'other')",
        )
        batch_op.create_check_constraint(
            "ck_study_sessions_time_order",
            "end_time IS NULL OR start_time IS NULL OR end_time > start_time",
        )
        batch_op.create_check_constraint(
            "ck_study_sessions_difficulty",
            "difficulty IS NULL OR difficulty IN ('easy', 'medium', 'hard')",
        )
        batch_op.create_check_constraint(
            "ck_study_sessions_productivity_range",
            "productivity IS NULL OR productivity BETWEEN 1 AND 5",
        )
        batch_op.create_unique_constraint(
            "uq_study_sessions_idempotency_key", ["idempotency_key"]
        )

    op.execute(
        sa.text(
            "UPDATE study_sessions SET title = 'Study session' WHERE title IS NULL"
        )
    )
    with op.batch_alter_table("study_sessions") as batch_op:
        batch_op.alter_column(
            "title",
            existing_type=sa.String(length=200),
            nullable=False,
        )

    op.create_index(
        "ix_study_sessions_subject_study_date",
        "study_sessions",
        ["subject_id", "study_date"],
        unique=False,
    )


def downgrade() -> None:
    bind = op.get_bind()
    unsupported_types = bind.execute(
        sa.text(
            "SELECT count(*) FROM study_sessions "
            "WHERE activity_type IN ('research', 'other')"
        )
    ).scalar_one()
    if unsupported_types:
        raise RuntimeError(
            "Cannot downgrade while study sessions use the research or other "
            "activity type; update those records first."
        )

    op.drop_index(
        "ix_study_sessions_subject_study_date",
        table_name="study_sessions",
    )
    with op.batch_alter_table("study_sessions") as batch_op:
        batch_op.drop_constraint(
            "uq_study_sessions_idempotency_key", type_="unique"
        )
        batch_op.drop_constraint("ck_study_sessions_time_order", type_="check")
        batch_op.drop_constraint("ck_study_sessions_difficulty", type_="check")
        batch_op.drop_constraint(
            "ck_study_sessions_productivity_range", type_="check"
        )
        batch_op.drop_constraint(
            "ck_study_sessions_activity_type", type_="check"
        )
        batch_op.create_check_constraint(
            "ck_study_sessions_activity_type",
            "activity_type IN ('theory', 'practical_coding', 'exercises', "
            "'projects', 'revision', 'interview_preparation')",
        )
        batch_op.drop_column("title")
        batch_op.drop_column("start_time")
        batch_op.drop_column("end_time")
        batch_op.drop_column("difficulty")
        batch_op.drop_column("productivity")
        batch_op.drop_column("idempotency_key")
