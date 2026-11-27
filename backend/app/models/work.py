import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    and_,
)
from sqlalchemy.orm import Mapped, foreign, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKey
from app.models.roadmap import Topic

if TYPE_CHECKING:
    from app.models.roadmap import Subject


class Assignment(UUIDPrimaryKey, TimestampMixin, Base):
    __tablename__ = "assignments"
    __table_args__ = (
        CheckConstraint(
            "priority IN ('low', 'medium', 'high')", name="ck_assignments_priority"
        ),
        CheckConstraint(
            "status IN ('not_started', 'in_progress', 'completed', 'on_hold', 'submitted')",
            name="ck_assignments_status",
        ),
        CheckConstraint(
            "estimated_minutes IS NULL OR estimated_minutes >= 0",
            name="ck_assignments_estimated_minutes",
        ),
        CheckConstraint(
            "actual_minutes IS NULL OR actual_minutes >= 0",
            name="ck_assignments_actual_minutes",
        ),
        CheckConstraint(
            "assigned_date IS NULL OR due_date IS NULL OR due_date >= assigned_date",
            name="ck_assignments_date_order",
        ),
        ForeignKeyConstraint(
            ["topic_id", "subject_id"],
            ["topics.id", "topics.subject_id"],
            name="fk_assignments_topic_subject",
            ondelete="RESTRICT",
        ),
        Index("ix_assignments_status_due_date", "status", "due_date"),
    )

    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False,
        index=True,
    )
    topic_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    assigned_date: Mapped[date | None] = mapped_column(Date)
    due_date: Mapped[date | None] = mapped_column(Date, index=True)
    estimated_minutes: Mapped[int | None] = mapped_column(Integer)
    actual_minutes: Mapped[int | None] = mapped_column(Integer)
    priority: Mapped[str] = mapped_column(
        String(20), nullable=False, default="medium", server_default="medium"
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="not_started", server_default="not_started"
    )
    submission_url: Mapped[str | None] = mapped_column(Text)
    remarks: Mapped[str | None] = mapped_column(Text)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    subject: Mapped["Subject"] = relationship(
        back_populates="assignments", foreign_keys=[subject_id]
    )
    topic: Mapped["Topic | None"] = relationship(
        primaryjoin=lambda: and_(
            Topic.id == foreign(Assignment.topic_id),
            Topic.subject_id == Assignment.subject_id,
        ),
        back_populates="assignments",
    )


class Project(UUIDPrimaryKey, TimestampMixin, Base):
    __tablename__ = "projects"
    __table_args__ = (
        CheckConstraint(
            "category IN ('mini_project', 'capstone', 'other')",
            name="ck_projects_category",
        ),
        CheckConstraint(
            "status IN ('planned', 'in_progress', 'on_hold', 'completed', 'cancelled')",
            name="ck_projects_status",
        ),
        CheckConstraint(
            "deadline IS NULL OR start_date IS NULL OR deadline >= start_date",
            name="ck_projects_date_order",
        ),
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    start_date: Mapped[date | None] = mapped_column(Date)
    deadline: Mapped[date | None] = mapped_column(Date, index=True)
    github_url: Mapped[str | None] = mapped_column(Text)
    documentation_url: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="planned", server_default="planned"
    )

    stages: Mapped[list["ProjectStage"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    tasks: Mapped[list["ProjectTask"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
        foreign_keys="ProjectTask.project_id",
    )
    technologies: Mapped[list["ProjectTechnology"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class ProjectStage(UUIDPrimaryKey, TimestampMixin, Base):
    __tablename__ = "project_stages"
    __table_args__ = (
        CheckConstraint(
            "status IN ('not_started', 'in_progress', 'completed', 'blocked')",
            name="ck_project_stages_status",
        ),
        UniqueConstraint("project_id", "name", name="uq_project_stages_project_name"),
        UniqueConstraint(
            "project_id", "display_order", name="uq_project_stages_project_order"
        ),
        UniqueConstraint("id", "project_id", name="uq_project_stages_id_project"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="not_started", server_default="not_started"
    )

    project: Mapped["Project"] = relationship(back_populates="stages")
    tasks: Mapped[list["ProjectTask"]] = relationship(
        primaryjoin=lambda: and_(
            ProjectStage.id == foreign(ProjectTask.stage_id),
            ProjectStage.project_id == ProjectTask.project_id,
        ),
        back_populates="stage",
    )


class ProjectTask(UUIDPrimaryKey, TimestampMixin, Base):
    __tablename__ = "project_tasks"
    __table_args__ = (
        CheckConstraint(
            "status IN ('not_started', 'in_progress', 'completed', 'blocked')",
            name="ck_project_tasks_status",
        ),
        ForeignKeyConstraint(
            ["stage_id", "project_id"],
            ["project_stages.id", "project_stages.project_id"],
            name="fk_project_tasks_stage_project",
            ondelete="RESTRICT",
        ),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False,
        index=True,
    )
    stage_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    due_date: Mapped[date | None] = mapped_column(Date, index=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="not_started", server_default="not_started"
    )
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    project: Mapped["Project"] = relationship(
        back_populates="tasks", foreign_keys=[project_id]
    )
    stage: Mapped["ProjectStage | None"] = relationship(
        primaryjoin=lambda: and_(
            ProjectStage.id == foreign(ProjectTask.stage_id),
            ProjectStage.project_id == ProjectTask.project_id,
        ),
        back_populates="tasks",
    )


class ProjectTechnology(UUIDPrimaryKey, TimestampMixin, Base):
    __tablename__ = "project_technologies"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "technology_name", name="uq_project_technologies_name"
        ),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False,
        index=True,
    )
    technology_name: Mapped[str] = mapped_column(String(100), nullable=False)

    project: Mapped["Project"] = relationship(back_populates="technologies")
