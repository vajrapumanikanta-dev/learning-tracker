import uuid
from datetime import date, datetime, time
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    JSON,
    SmallInteger,
    String,
    Text,
    Time,
    UniqueConstraint,
    Uuid,
    and_,
)
from sqlalchemy.orm import Mapped, foreign, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKey
from app.models.roadmap import Topic

if TYPE_CHECKING:
    from app.models.roadmap import Subject


class StudySession(UUIDPrimaryKey, TimestampMixin, Base):
    __tablename__ = "study_sessions"
    __table_args__ = (
        CheckConstraint(
            "activity_type IN ('theory', 'practical_coding', 'exercises', "
            "'projects', 'revision', 'interview_preparation', 'research', 'other')",
            name="ck_study_sessions_activity_type",
        ),
        CheckConstraint(
            "status IN ('planned', 'completed', 'skipped')",
            name="ck_study_sessions_status",
        ),
        CheckConstraint(
            "planned_minutes >= 0 AND actual_minutes >= 0",
            name="ck_study_sessions_minutes_nonnegative",
        ),
        CheckConstraint(
            "end_time IS NULL OR start_time IS NULL OR end_time > start_time",
            name="ck_study_sessions_time_order",
        ),
        CheckConstraint(
            "difficulty IS NULL OR difficulty IN ('easy', 'medium', 'hard')",
            name="ck_study_sessions_difficulty",
        ),
        CheckConstraint(
            "productivity IS NULL OR productivity BETWEEN 1 AND 5",
            name="ck_study_sessions_productivity_range",
        ),
        UniqueConstraint("idempotency_key", name="uq_study_sessions_idempotency_key"),
        ForeignKeyConstraint(
            ["topic_id", "subject_id"],
            ["topics.id", "topics.subject_id"],
            name="fk_study_sessions_topic_subject",
            ondelete="RESTRICT",
        ),
        Index("ix_study_sessions_study_date_status", "study_date", "status"),
        Index("ix_study_sessions_subject_study_date", "subject_id", "study_date"),
    )

    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            "subjects.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )
    topic_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), index=True)
    title: Mapped[str] = mapped_column(
        String(200), nullable=False, default="Study session"
    )
    study_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    activity_type: Mapped[str] = mapped_column(String(30), nullable=False)
    start_time: Mapped[time | None] = mapped_column(Time)
    end_time: Mapped[time | None] = mapped_column(Time)
    planned_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    actual_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    difficulty: Mapped[str | None] = mapped_column(String(10))
    productivity: Mapped[int | None] = mapped_column(SmallInteger)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="planned", server_default="planned"
    )
    notes: Mapped[str | None] = mapped_column(Text)
    idempotency_key: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))

    subject: Mapped["Subject"] = relationship(
        back_populates="study_sessions", foreign_keys=[subject_id]
    )
    topic: Mapped["Topic | None"] = relationship(
        primaryjoin=lambda: and_(
            Topic.id == foreign(StudySession.topic_id),
            Topic.subject_id == StudySession.subject_id,
        ),
        back_populates="study_sessions",
    )


class Revision(UUIDPrimaryKey, TimestampMixin, Base):
    __tablename__ = "revisions"
    __table_args__ = (
        CheckConstraint(
            "priority IN ('low', 'medium', 'high')",
            name="ck_revisions_priority",
        ),
        CheckConstraint(
            "status IN ('pending', 'completed', 'skipped')",
            name="ck_revisions_status",
        ),
        CheckConstraint(
            "understanding_level IS NULL OR "
            "(understanding_level >= 1 AND understanding_level <= 5)",
            name="ck_revisions_understanding_range",
        ),
        CheckConstraint(
            "status != 'completed' OR completed_at IS NOT NULL",
            name="ck_revisions_completed_timestamp",
        ),
        ForeignKeyConstraint(
            ["topic_id", "subject_id"],
            ["topics.id", "topics.subject_id"],
            name="fk_revisions_topic_subject",
            ondelete="RESTRICT",
        ),
        Index("ix_revisions_scheduled_for_status", "scheduled_for", "status"),
        Index("ix_revisions_scheduled_for_completed_at", "scheduled_for", "completed_at"),
    )

    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            "subjects.id",
            name="fk_revisions_subject_id_subjects",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )
    topic_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("topics.id", ondelete="RESTRICT"), nullable=True,
        index=True,
    )
    scheduled_for: Mapped[date] = mapped_column(Date, nullable=False)
    scheduled_time: Mapped[time | None] = mapped_column(Time)
    title: Mapped[str] = mapped_column(
        String(200), nullable=False, default="Revision", server_default="Revision"
    )
    priority: Mapped[str] = mapped_column(
        String(20), nullable=False, default="medium", server_default="medium"
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", server_default="pending"
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    understanding_level: Mapped[int | None] = mapped_column(Integer)
    notes: Mapped[str | None] = mapped_column(Text)

    subject: Mapped["Subject"] = relationship(
        back_populates="revisions", foreign_keys=[subject_id]
    )
    topic: Mapped["Topic | None"] = relationship(
        primaryjoin=lambda: and_(
            Topic.id == foreign(Revision.topic_id),
            Topic.subject_id == Revision.subject_id,
        ),
        back_populates="revisions",
        foreign_keys=lambda: [Revision.topic_id],
    )


class Notification(UUIDPrimaryKey, TimestampMixin, Base):
    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint(
            "category IN ('assignment_due', 'revision_due')",
            name="ck_notifications_category",
        ),
        CheckConstraint(
            "source_type IN ('assignment', 'revision')",
            name="ck_notifications_source_type",
        ),
        UniqueConstraint(
            "source_type",
            "source_id",
            "category",
            name="uq_notifications_source_category",
        ),
        Index("ix_notifications_dismissed_read", "dismissed_at", "read_at"),
    )

    category: Mapped[str] = mapped_column(String(30), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    source_type: Mapped[str] = mapped_column(String(20), nullable=False)
    source_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    dismissed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class LearningResource(UUIDPrimaryKey, TimestampMixin, Base):
    __tablename__ = "learning_resources"
    __table_args__ = (
        CheckConstraint(
            "(subject_id IS NOT NULL AND topic_id IS NULL) OR "
            "(subject_id IS NULL AND topic_id IS NOT NULL)",
            name="ck_learning_resources_single_parent",
        ),
        CheckConstraint(
            "resource_type IN ('article', 'video', 'course', 'documentation', "
            "'book', 'repository', 'other')",
            name="ck_learning_resources_type",
        ),
        UniqueConstraint(
            "subject_id", "url", name="uq_learning_resources_subject_url"
        ),
        UniqueConstraint("topic_id", "url", name="uq_learning_resources_topic_url"),
        Index("ix_learning_resources_subject_id", "subject_id"),
        Index("ix_learning_resources_topic_id", "topic_id"),
    )

    subject_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("subjects.id", ondelete="CASCADE")
    )
    topic_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("topics.id", ondelete="CASCADE")
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    resource_type: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    subject: Mapped["Subject | None"] = relationship(back_populates="learning_resources")
    topic: Mapped["Topic | None"] = relationship(back_populates="learning_resources")


class InterviewQuestion(UUIDPrimaryKey, TimestampMixin, Base):
    __tablename__ = "interview_questions"
    __table_args__ = (
        CheckConstraint(
            "difficulty IN ('beginner', 'intermediate', 'advanced')",
            name="ck_interview_questions_difficulty",
        ),
        CheckConstraint(
            "practice_status IN ('not_started', 'in_progress', 'practiced', "
            "'needs_revision')",
            name="ck_interview_questions_practice_status",
        ),
        CheckConstraint(
            "confidence_level IS NULL OR "
            "(confidence_level >= 1 AND confidence_level <= 5)",
            name="ck_interview_questions_confidence_range",
        ),
        Index("ix_interview_questions_subject_status", "subject_id", "practice_status"),
    )

    subject_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("subjects.id", ondelete="SET NULL"), index=True
    )
    category: Mapped[str] = mapped_column(String(120), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str | None] = mapped_column(Text)
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False)
    practice_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="not_started", server_default="not_started"
    )
    confidence_level: Mapped[int | None] = mapped_column(Integer)
    last_practiced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)

    subject: Mapped["Subject | None"] = relationship(
        back_populates="interview_questions", foreign_keys=[subject_id]
    )


class ActivityLog(UUIDPrimaryKey, Base):
    __tablename__ = "activity_logs"
    __table_args__ = (
        Index("ix_activity_logs_occurred_at", "occurred_at"),
        Index("ix_activity_logs_entity", "entity_type", "entity_id"),
    )

    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    summary: Mapped[str] = mapped_column(String(300), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    details: Mapped[dict[str, object] | None] = mapped_column(JSON)
