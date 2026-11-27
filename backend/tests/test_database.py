import uuid
from datetime import date
import os

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.database.base import Base
from app.database.session import engine
from app.models import Phase, Revision, StudySession, Subject, Topic, Week


def test_schema_metadata_contains_expected_tables():
    expected_tables = {
        "phases",
        "weeks",
        "subjects",
        "subject_weeks",
        "topics",
        "topic_prerequisites",
        "subtopics",
        "study_sessions",
        "assignments",
        "projects",
        "project_stages",
        "project_tasks",
        "project_technologies",
        "revisions",
        "notifications",
        "interview_questions",
        "learning_resources",
        "activity_logs",
        "auth_users",
        "auth_sessions",
    }

    assert expected_tables <= Base.metadata.tables.keys()


def test_study_and_revision_subject_foreign_key_names_match_their_tables():
    study_subject_fk = next(
        constraint
        for constraint in StudySession.__table__.foreign_key_constraints
        if constraint.column_keys == ["subject_id"]
    )
    revision_subject_fk = next(
        constraint
        for constraint in Revision.__table__.foreign_key_constraints
        if constraint.column_keys == ["subject_id"]
    )

    assert study_subject_fk.name is None
    assert revision_subject_fk.name == "fk_revisions_subject_id_subjects"


def test_postgres_settings_hide_password_in_representations():
    password = "local-test-secret"
    settings = Settings(
        database_url=None,
        postgres_host="localhost",
        postgres_port=5432,
        postgres_db="learning_tracker",
        postgres_user="postgres",
        postgres_password=password,
    )

    assert settings.sqlalchemy_url.drivername == "postgresql+psycopg"
    assert password not in repr(settings)
    assert password not in repr(settings.sqlalchemy_url)


def test_phase_crud_and_roadmap_relationships(sqlite_session):
    phase = Phase(name="Test phase", display_order=1, duration_weeks=4)
    week = Week(week_number=1, title="Test week", phase=phase)
    subject = Subject(name="Test subject", phase=phase, weeks=[week])
    topic = Topic(name="Test topic", subject=subject)
    session_record = StudySession(
        subject=subject,
        topic=topic,
        study_date=date(2026, 1, 1),
        activity_type="theory",
        planned_minutes=30,
        actual_minutes=25,
    )
    sqlite_session.add_all([phase, week, subject, topic, session_record])
    sqlite_session.flush()

    phase_id = phase.id
    assert sqlite_session.get(Phase, phase_id).subjects[0].topics[0].name == "Test topic"
    assert subject.weeks[0].week_number == 1
    assert topic.study_sessions[0].actual_minutes == 25

    phase.name = "Updated phase"
    sqlite_session.flush()
    assert sqlite_session.get(Phase, phase_id).name == "Updated phase"

    sqlite_session.delete(session_record)
    sqlite_session.flush()
    assert sqlite_session.get(StudySession, session_record.id) is None


def test_study_session_rejects_topic_from_another_subject(sqlite_session):
    phase = Phase(name="Phase", display_order=1, duration_weeks=4)
    subject_a = Subject(name="Subject A", phase=phase)
    subject_b = Subject(name="Subject B", phase=phase)
    topic_b = Topic(name="Topic B", subject=subject_b)
    sqlite_session.add_all([subject_a, topic_b])
    sqlite_session.flush()

    sqlite_session.add(
        StudySession(
            subject=subject_a,
            topic=topic_b,
            study_date=date(2026, 1, 1),
            activity_type="theory",
            planned_minutes=10,
            actual_minutes=10,
        )
    )
    with pytest.raises(IntegrityError):
        sqlite_session.flush()
    sqlite_session.rollback()


def test_subject_cannot_link_to_week_in_another_phase(sqlite_session):
    phase_a = Phase(name="Phase A", display_order=1, duration_weeks=4)
    phase_b = Phase(name="Phase B", display_order=2, duration_weeks=4)
    subject = Subject(name="Subject", phase=phase_a)
    week = Week(week_number=1, title="Week", phase=phase_b)
    sqlite_session.add_all([subject, week])
    sqlite_session.flush()

    subject.weeks.append(week)
    with pytest.raises(IntegrityError):
        sqlite_session.flush()
    sqlite_session.rollback()


@pytest.mark.skipif(
    os.getenv("LEARNING_TRACKER_TEST_DB_CONFIGURED") != "1",
    reason="Configure a database URL or PostgreSQL credentials in the project-root .env",
)
def test_configured_postgresql_connection_and_phase_crud():
    with engine.connect() as connection:
        transaction = connection.begin()
        session = Session(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        try:
            assert connection.execute(text("SELECT 1")).scalar_one() == 1
            phase = Phase(
                name=f"DB CRUD {uuid.uuid4()}",
                display_order=int(uuid.uuid4().int % 2_000_000_000),
                duration_weeks=1,
            )
            session.add(phase)
            session.commit()
            phase_id = phase.id

            loaded_phase = session.get(Phase, phase_id)
            assert loaded_phase is not None
            loaded_phase.description = "Updated within rollback-only test"
            session.commit()
            assert session.get(Phase, phase_id).description == (
                "Updated within rollback-only test"
            )

            session.delete(loaded_phase)
            session.commit()
            assert session.get(Phase, phase_id) is None
        finally:
            session.close()
            transaction.rollback()
