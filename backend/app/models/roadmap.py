import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    and_,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.ext.associationproxy import association_proxy
from sqlalchemy.orm import Mapped, foreign, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKey

if TYPE_CHECKING:
    from app.models.learning import (
        InterviewQuestion,
        LearningResource,
        Revision,
        StudySession,
    )
    from app.models.work import Assignment


def _subject_week_subject_join():
    return and_(
        Subject.id == foreign(SubjectWeek.subject_id),
        Subject.phase_id == SubjectWeek.phase_id,
    )


def _subject_week_week_join():
    return and_(
        Week.id == foreign(SubjectWeek.week_id),
        Week.phase_id == SubjectWeek.phase_id,
    )


def _topic_study_sessions_join():
    from app.models.learning import StudySession

    return and_(
        Topic.id == foreign(StudySession.topic_id),
        Topic.subject_id == StudySession.subject_id,
    )


def _topic_assignments_join():
    from app.models.work import Assignment

    return and_(
        Topic.id == foreign(Assignment.topic_id),
        Topic.subject_id == Assignment.subject_id,
    )


topic_prerequisites = Table(
    "topic_prerequisites",
    Base.metadata,
    Column(
        "topic_id",
        Uuid(as_uuid=True),
        ForeignKey("topics.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "prerequisite_topic_id",
        Uuid(as_uuid=True),
        ForeignKey("topics.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    CheckConstraint(
        "topic_id <> prerequisite_topic_id",
        name="ck_topic_prerequisites_not_self",
    ),
)


class Phase(UUIDPrimaryKey, TimestampMixin, Base):
    __tablename__ = "phases"
    __table_args__ = (
        CheckConstraint("duration_weeks > 0", name="ck_phases_duration_positive"),
        CheckConstraint(
            "status IN ('not_started', 'in_progress', 'completed')",
            name="ck_phases_status",
        ),
        CheckConstraint(
            "target_end_date IS NULL OR start_date IS NULL OR "
            "target_end_date >= start_date",
            name="ck_phases_date_order",
        ),
        UniqueConstraint("display_order", name="uq_phases_display_order"),
        UniqueConstraint("name", name="uq_phases_name"),
    )

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_weeks: Mapped[int] = mapped_column(Integer, nullable=False)
    start_date: Mapped[date | None] = mapped_column(Date)
    target_end_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="not_started", server_default="not_started"
    )

    weeks: Mapped[list["Week"]] = relationship(back_populates="phase")
    subjects: Mapped[list["Subject"]] = relationship(back_populates="phase")


class Week(UUIDPrimaryKey, TimestampMixin, Base):
    __tablename__ = "weeks"
    __table_args__ = (
        CheckConstraint(
            "week_number >= 1 AND week_number <= 36",
            name="ck_weeks_number_range",
        ),
        UniqueConstraint("week_number", name="uq_weeks_week_number"),
        UniqueConstraint("id", "phase_id", name="uq_weeks_id_phase"),
    )

    phase_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("phases.id", ondelete="RESTRICT"), nullable=False,
        index=True,
    )
    week_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    goal: Mapped[str | None] = mapped_column(Text)

    phase: Mapped["Phase"] = relationship(back_populates="weeks")
    subject_links: Mapped[list["SubjectWeek"]] = relationship(
        primaryjoin=_subject_week_week_join,
        back_populates="week",
        cascade="all, delete-orphan",
    )
    subjects = association_proxy(
        "subject_links",
        "subject",
        creator=lambda subject: SubjectWeek(subject=subject, phase=subject.phase),
    )


class Subject(UUIDPrimaryKey, TimestampMixin, Base):
    __tablename__ = "subjects"
    __table_args__ = (
        CheckConstraint(
            "status IN ('not_started', 'in_progress', 'completed')",
            name="ck_subjects_status",
        ),
        CheckConstraint(
            "target_end_date IS NULL OR start_date IS NULL OR "
            "target_end_date >= start_date",
            name="ck_subjects_date_order",
        ),
        UniqueConstraint("phase_id", "name", name="uq_subjects_phase_name"),
        UniqueConstraint("id", "phase_id", name="uq_subjects_id_phase"),
    )

    phase_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("phases.id", ondelete="RESTRICT"), nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    start_date: Mapped[date | None] = mapped_column(Date)
    target_end_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="not_started", server_default="not_started"
    )

    phase: Mapped["Phase"] = relationship(back_populates="subjects")
    week_links: Mapped[list["SubjectWeek"]] = relationship(
        primaryjoin=_subject_week_subject_join,
        back_populates="subject",
        cascade="all, delete-orphan",
    )
    weeks = association_proxy(
        "week_links",
        "week",
        creator=lambda week: SubjectWeek(week=week, phase=week.phase),
    )
    topics: Mapped[list["Topic"]] = relationship(
        back_populates="subject", cascade="all, delete-orphan"
    )
    study_sessions: Mapped[list["StudySession"]] = relationship(
        back_populates="subject", foreign_keys="StudySession.subject_id"
    )
    assignments: Mapped[list["Assignment"]] = relationship(
        back_populates="subject", foreign_keys="Assignment.subject_id"
    )
    revisions: Mapped[list["Revision"]] = relationship(
        back_populates="subject", foreign_keys="Revision.subject_id"
    )
    learning_resources: Mapped[list["LearningResource"]] = relationship(
        back_populates="subject", cascade="all, delete-orphan"
    )
    interview_questions: Mapped[list["InterviewQuestion"]] = relationship(
        back_populates="subject"
    )


class SubjectWeek(Base):
    __tablename__ = "subject_weeks"
    __table_args__ = (
        ForeignKeyConstraint(
            ["subject_id", "phase_id"],
            ["subjects.id", "subjects.phase_id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["week_id", "phase_id"],
            ["weeks.id", "weeks.phase_id"],
            ondelete="CASCADE",
        ),
    )

    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    week_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    phase_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("phases.id", ondelete="CASCADE"), nullable=False
    )

    subject: Mapped["Subject"] = relationship(
        primaryjoin=_subject_week_subject_join,
        back_populates="week_links",
        foreign_keys=lambda: [SubjectWeek.subject_id],
    )
    week: Mapped["Week"] = relationship(
        primaryjoin=_subject_week_week_join,
        back_populates="subject_links",
        foreign_keys=lambda: [SubjectWeek.week_id],
    )
    phase: Mapped["Phase"] = relationship(foreign_keys=[phase_id])


class Topic(UUIDPrimaryKey, TimestampMixin, Base):
    __tablename__ = "topics"
    __table_args__ = (
        CheckConstraint(
            "status IN ('not_started', 'in_progress', 'completed')",
            name="ck_topics_status",
        ),
        CheckConstraint(
            "difficulty IS NULL OR difficulty IN "
            "('beginner', 'intermediate', 'advanced')",
            name="ck_topics_difficulty",
        ),
        CheckConstraint(
            "priority IN ('low', 'medium', 'high')", name="ck_topics_priority"
        ),
        CheckConstraint(
            "estimated_minutes IS NULL OR estimated_minutes >= 0",
            name="ck_topics_estimated_minutes",
        ),
        CheckConstraint(
            "completed_at IS NULL OR started_at IS NULL OR completed_at >= started_at",
            name="ck_topics_date_order",
        ),
        UniqueConstraint("subject_id", "name", name="uq_topics_subject_name"),
        UniqueConstraint("id", "subject_id", name="uq_topics_id_subject"),
    )

    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    difficulty: Mapped[str | None] = mapped_column(String(20))
    priority: Mapped[str] = mapped_column(
        String(20), nullable=False, default="medium", server_default="medium"
    )
    estimated_minutes: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="not_started", server_default="not_started"
    )
    started_at: Mapped[date | None] = mapped_column(Date)
    completed_at: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    subject: Mapped["Subject"] = relationship(back_populates="topics")
    subtopics: Mapped[list["Subtopic"]] = relationship(
        back_populates="topic", cascade="all, delete-orphan"
    )
    prerequisites: Mapped[list["Topic"]] = relationship(
        secondary=topic_prerequisites,
        primaryjoin=lambda: Topic.id == topic_prerequisites.c.topic_id,
        secondaryjoin=lambda: Topic.id == topic_prerequisites.c.prerequisite_topic_id,
        back_populates="required_by",
    )
    required_by: Mapped[list["Topic"]] = relationship(
        secondary=topic_prerequisites,
        primaryjoin=lambda: Topic.id == topic_prerequisites.c.prerequisite_topic_id,
        secondaryjoin=lambda: Topic.id == topic_prerequisites.c.topic_id,
        back_populates="prerequisites",
    )
    study_sessions: Mapped[list["StudySession"]] = relationship(
        primaryjoin=_topic_study_sessions_join,
        back_populates="topic",
    )
    assignments: Mapped[list["Assignment"]] = relationship(
        primaryjoin=_topic_assignments_join,
        back_populates="topic",
    )
    revisions: Mapped[list["Revision"]] = relationship(
        back_populates="topic",
        foreign_keys="Revision.topic_id",
    )
    learning_resources: Mapped[list["LearningResource"]] = relationship(
        back_populates="topic", cascade="all, delete-orphan"
    )


class Subtopic(UUIDPrimaryKey, TimestampMixin, Base):
    __tablename__ = "subtopics"
    __table_args__ = (
        CheckConstraint(
            "status IN ('not_started', 'in_progress', 'completed')",
            name="ck_subtopics_status",
        ),
        UniqueConstraint("topic_id", "name", name="uq_subtopics_topic_name"),
    )

    topic_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("topics.id", ondelete="RESTRICT"), nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="not_started", server_default="not_started"
    )
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    topic: Mapped["Topic"] = relationship(back_populates="subtopics")
