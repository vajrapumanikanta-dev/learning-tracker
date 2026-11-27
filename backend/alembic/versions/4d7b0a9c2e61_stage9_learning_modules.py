"""Add Stage 9 revision, assignment, and in-app notification fields.

Revision ID: 4d7b0a9c2e61
Revises: 8e6e1d7f0a31
Create Date: 2026-12-01
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "4d7b0a9c2e61"
down_revision: Union[str, None] = "8e6e1d7f0a31"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("assignments") as batch_op:
        batch_op.add_column(sa.Column("assigned_date", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("estimated_minutes", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("actual_minutes", sa.Integer(), nullable=True))
        batch_op.drop_constraint("ck_assignments_status", type_="check")
        batch_op.create_check_constraint(
            "ck_assignments_status",
            "status IN ('not_started', 'in_progress', 'completed', 'on_hold', 'submitted')",
        )
        batch_op.create_check_constraint(
            "ck_assignments_estimated_minutes",
            "estimated_minutes IS NULL OR estimated_minutes >= 0",
        )
        batch_op.create_check_constraint(
            "ck_assignments_actual_minutes",
            "actual_minutes IS NULL OR actual_minutes >= 0",
        )
        batch_op.create_check_constraint(
            "ck_assignments_date_order",
            "assigned_date IS NULL OR due_date IS NULL OR due_date >= assigned_date",
        )

    op.create_index(
        "ix_assignments_status_due_date",
        "assignments",
        ["status", "due_date"],
        unique=False,
    )

    with op.batch_alter_table("revisions") as batch_op:
        batch_op.add_column(sa.Column("subject_id", sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column("scheduled_time", sa.Time(), nullable=True))
        batch_op.add_column(sa.Column("title", sa.String(length=200), nullable=True))
        batch_op.add_column(sa.Column("priority", sa.String(length=20), nullable=True))
        batch_op.add_column(sa.Column("status", sa.String(length=20), nullable=True))

    op.execute(
        sa.text(
            "UPDATE revisions "
            "SET subject_id = (SELECT topics.subject_id FROM topics "
            "WHERE topics.id = revisions.topic_id)"
        )
    )
    op.execute(sa.text("UPDATE revisions SET title = 'Revision' WHERE title IS NULL"))
    op.execute(sa.text("UPDATE revisions SET priority = 'medium' WHERE priority IS NULL"))
    op.execute(
        sa.text(
            "UPDATE revisions "
            "SET status = CASE WHEN completed_at IS NULL THEN 'pending' "
            "ELSE 'completed' END WHERE status IS NULL"
        )
    )

    with op.batch_alter_table("revisions") as batch_op:
        batch_op.alter_column(
            "subject_id",
            existing_type=sa.Uuid(),
            nullable=False,
        )
        batch_op.alter_column(
            "topic_id",
            existing_type=sa.Uuid(),
            nullable=True,
        )
        batch_op.alter_column(
            "title",
            existing_type=sa.String(length=200),
            nullable=False,
            server_default="Revision",
        )
        batch_op.alter_column(
            "priority",
            existing_type=sa.String(length=20),
            nullable=False,
            server_default="medium",
        )
        batch_op.alter_column(
            "status",
            existing_type=sa.String(length=20),
            nullable=False,
            server_default="pending",
        )
        batch_op.create_foreign_key(
            "fk_revisions_subject_id_subjects",
            "subjects",
            ["subject_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        batch_op.create_foreign_key(
            "fk_revisions_topic_subject",
            "topics",
            ["topic_id", "subject_id"],
            ["id", "subject_id"],
            ondelete="RESTRICT",
        )
        batch_op.create_check_constraint(
            "ck_revisions_priority",
            "priority IN ('low', 'medium', 'high')",
        )
        batch_op.create_check_constraint(
            "ck_revisions_status",
            "status IN ('pending', 'completed', 'skipped')",
        )
        batch_op.create_check_constraint(
            "ck_revisions_completed_timestamp",
            "status != 'completed' OR completed_at IS NOT NULL",
        )

    op.create_index("ix_revisions_subject_id", "revisions", ["subject_id"], unique=False)
    op.create_index(
        "ix_revisions_scheduled_for_status",
        "revisions",
        ["scheduled_for", "status"],
        unique=False,
    )

    op.create_table(
        "notifications",
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("source_type", sa.String(length=20), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("dismissed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "id",
            sa.Uuid(),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "category IN ('assignment_due', 'revision_due')",
            name="ck_notifications_category",
        ),
        sa.CheckConstraint(
            "source_type IN ('assignment', 'revision')",
            name="ck_notifications_source_type",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "source_type",
            "source_id",
            "category",
            name="uq_notifications_source_category",
        ),
    )
    op.create_index(
        "ix_notifications_dismissed_read",
        "notifications",
        ["dismissed_at", "read_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_notifications_dismissed_read", table_name="notifications")
    op.drop_table("notifications")

    op.drop_index(
        "ix_revisions_scheduled_for_status",
        table_name="revisions",
    )
    op.drop_index("ix_revisions_subject_id", table_name="revisions")
    with op.batch_alter_table("revisions") as batch_op:
        batch_op.drop_constraint("fk_revisions_topic_subject", type_="foreignkey")
        batch_op.drop_constraint(
            "fk_revisions_subject_id_subjects", type_="foreignkey"
        )
        batch_op.drop_constraint("ck_revisions_priority", type_="check")
        batch_op.drop_constraint("ck_revisions_status", type_="check")
        batch_op.drop_constraint("ck_revisions_completed_timestamp", type_="check")
        batch_op.drop_column("subject_id")
        batch_op.drop_column("scheduled_time")
        batch_op.drop_column("title")
        batch_op.drop_column("priority")
        batch_op.drop_column("status")
        batch_op.alter_column(
            "topic_id",
            existing_type=sa.Uuid(),
            nullable=False,
        )

    op.drop_index("ix_assignments_status_due_date", table_name="assignments")
    with op.batch_alter_table("assignments") as batch_op:
        batch_op.drop_constraint("ck_assignments_status", type_="check")
        batch_op.drop_constraint("ck_assignments_estimated_minutes", type_="check")
        batch_op.drop_constraint("ck_assignments_actual_minutes", type_="check")
        batch_op.drop_constraint("ck_assignments_date_order", type_="check")
        batch_op.create_check_constraint(
            "ck_assignments_status",
            "status IN ('not_started', 'in_progress', 'completed', 'submitted')",
        )
        batch_op.drop_column("assigned_date")
        batch_op.drop_column("estimated_minutes")
        batch_op.drop_column("actual_minutes")
