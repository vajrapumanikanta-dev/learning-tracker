from datetime import date, datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from app.database.session import get_db
from app.main import create_app
from app.auth.dependencies import require_authenticated_request
from app.models import (
    ActivityLog,
    Assignment,
    Phase,
    Revision,
    StudySession,
    Subject,
    Topic,
)
from app.services.dashboard import get_dashboard_summary


@pytest.fixture
def dashboard_client(sqlite_session):
    application = create_app()

    def override_get_db():
        yield sqlite_session

    application.dependency_overrides[get_db] = override_get_db
    application.dependency_overrides[require_authenticated_request] = lambda: None
    try:
        with TestClient(application) as client:
            yield client
    finally:
        application.dependency_overrides.clear()


def test_dashboard_endpoint_returns_empty_database_summary(dashboard_client):
    response = dashboard_client.get("/api/v1/dashboard/summary")

    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["overview"] == {
        "overall_progress_percent": 0.0,
        "total_subjects": 0,
        "completed_subjects": 0,
        "total_topics": 0,
        "completed_topics": 0,
        "total_study_hours": 0.0,
    }
    assert payload["current_phase"] is None
    assert payload["today"]["planned_minutes"] == 0
    assert payload["today"]["actual_minutes"] == 0
    assert payload["weekly"]["session_count"] == 0
    assert payload["monthly"]["session_count"] == 0
    assert payload["phases"] == []
    assert payload["subjects"] == []
    assert payload["recent_activities"] == []
    assert payload["upcoming_tasks"] == []


def test_progress_uses_completed_topics_and_handles_subject_without_topics(
    sqlite_session,
):
    active_phase = Phase(
        name="Active phase",
        display_order=1,
        duration_weeks=4,
        status="in_progress",
    )
    next_phase = Phase(name="Next phase", display_order=2, duration_weeks=4)
    mixed_subject = Subject(name="Mixed subject", phase=active_phase)
    completed_subject = Subject(name="Completed subject", phase=active_phase)
    empty_subject = Subject(name="Empty subject", phase=next_phase)
    sqlite_session.add_all([mixed_subject, completed_subject, empty_subject])
    sqlite_session.flush()
    sqlite_session.add_all(
        [
            Topic(name="Done", subject=mixed_subject, status="completed"),
            Topic(name="In progress", subject=mixed_subject, status="in_progress"),
            Topic(name="Also done", subject=completed_subject, status="completed"),
        ]
    )
    sqlite_session.flush()

    summary = get_dashboard_summary(sqlite_session, date(2026, 4, 15))

    assert summary.overview.total_subjects == 3
    assert summary.overview.completed_subjects == 1
    assert summary.overview.total_topics == 3
    assert summary.overview.completed_topics == 2
    assert summary.overview.overall_progress_percent == pytest.approx(66.67)
    assert summary.current_phase is not None
    assert summary.current_phase.name == "Active phase"
    assert summary.phases[0].progress_percent == pytest.approx(66.67)
    subjects = {subject.name: subject for subject in summary.subjects}
    assert subjects["Mixed subject"].progress_percent == 50
    assert subjects["Completed subject"].is_completed is True
    assert subjects["Empty subject"].progress_percent == 0
    assert subjects["Empty subject"].is_completed is False


def test_study_statistics_apply_today_week_and_month_date_ranges(sqlite_session):
    phase = Phase(name="Phase", display_order=1, duration_weeks=4)
    subject = Subject(name="Subject", phase=phase)
    sqlite_session.add(subject)
    sqlite_session.flush()

    records = [
        (date(2026, 4, 15), 120, 60),
        (date(2026, 4, 13), 90, 45),
        (date(2026, 4, 12), 10, 10),
        (date(2026, 4, 1), 20, 5),
        (date(2026, 3, 31), 30, 20),
        (date(2026, 5, 1), 600, 0),
    ]
    sqlite_session.add_all(
        [
            StudySession(
                subject=subject,
                study_date=study_date,
                activity_type="theory",
                planned_minutes=planned,
                actual_minutes=actual,
                status="completed",
            )
            for study_date, planned, actual in records
        ]
    )
    sqlite_session.flush()

    summary = get_dashboard_summary(sqlite_session, date(2026, 4, 15))

    assert summary.today.planned_minutes == 120
    assert summary.today.actual_minutes == 60
    assert summary.today.session_count == 1
    assert summary.weekly.start_date == date(2026, 4, 13)
    assert summary.weekly.end_date == date(2026, 4, 19)
    assert summary.weekly.planned_minutes == 210
    assert summary.weekly.actual_minutes == 105
    assert summary.weekly.session_count == 2
    assert len(summary.weekly.days) == 7
    assert summary.monthly.start_date == date(2026, 4, 1)
    assert summary.monthly.end_date == date(2026, 4, 30)
    assert summary.monthly.planned_minutes == 240
    assert summary.monthly.actual_minutes == 120
    assert summary.monthly.session_count == 4
    assert summary.overview.total_study_hours == pytest.approx(140 / 60, abs=0.01)


def test_weekly_statistics_include_days_after_month_boundary(sqlite_session):
    phase = Phase(name="Phase", display_order=1, duration_weeks=4)
    subject = Subject(name="Subject", phase=phase)
    sqlite_session.add(subject)
    sqlite_session.flush()
    sqlite_session.add_all(
        [
            StudySession(
                subject=subject,
                study_date=study_date,
                activity_type="theory",
                planned_minutes=planned,
                actual_minutes=actual,
                status="completed",
            )
            for study_date, planned, actual in (
                (date(2026, 4, 30), 60, 40),
                (date(2026, 5, 1), 30, 20),
                (date(2026, 5, 3), 40, 30),
            )
        ]
    )
    sqlite_session.flush()

    summary = get_dashboard_summary(sqlite_session, date(2026, 4, 30))

    assert summary.weekly.end_date == date(2026, 5, 3)
    assert summary.weekly.planned_minutes == 130
    assert summary.weekly.actual_minutes == 90
    assert summary.weekly.session_count == 3
    assert summary.monthly.planned_minutes == 60
    assert summary.monthly.actual_minutes == 40
    assert summary.monthly.session_count == 1


def test_recent_activities_and_upcoming_tasks_are_database_driven(sqlite_session):
    today = date(2026, 4, 15)
    phase = Phase(name="Phase", display_order=1, duration_weeks=4)
    subject = Subject(name="Subject", phase=phase)
    topic = Topic(name="Topic", subject=subject)
    sqlite_session.add(topic)
    sqlite_session.flush()

    old_activity = ActivityLog(
        event_type="topic.updated",
        summary="Older topic activity",
        occurred_at=datetime(2026, 4, 1, tzinfo=timezone.utc),
        entity_type="topic",
        entity_id=topic.id,
    )
    new_activity = ActivityLog(
        event_type="topic.completed",
        summary="Recent topic activity",
        occurred_at=datetime(2026, 4, 14, tzinfo=timezone.utc),
        entity_type="topic",
        entity_id=topic.id,
    )
    sqlite_session.add_all(
        [
            old_activity,
            new_activity,
            Assignment(
                subject=subject,
                topic=topic,
                title="Due today",
                due_date=today,
            ),
            Assignment(
                subject=subject,
                title="Overdue",
                due_date=date(2026, 4, 14),
            ),
            Assignment(
                subject=subject,
                title="Already submitted",
                due_date=date(2026, 4, 16),
                status="submitted",
            ),
            Assignment(
                subject=subject,
                title="Upcoming",
                due_date=date(2026, 4, 16),
            ),
            Revision(subject=subject, topic=topic, scheduled_for=today),
            Revision(
                subject=subject,
                topic=topic,
                scheduled_for=date(2026, 4, 16),
                completed_at=datetime(2026, 4, 16, tzinfo=timezone.utc),
                status="completed",
            ),
        ]
    )
    sqlite_session.flush()

    summary = get_dashboard_summary(sqlite_session, today)

    assert [activity.summary for activity in summary.recent_activities] == [
        "Recent topic activity",
        "Older topic activity",
    ]
    assert [(task.task_type, task.title) for task in summary.upcoming_tasks] == [
        ("assignment", "Due today"),
        ("revision", "Review: Topic"),
        ("assignment", "Upcoming"),
    ]


def test_invalid_topic_status_is_rejected_by_schema(sqlite_session):
    phase = Phase(name="Phase", display_order=1, duration_weeks=4)
    subject = Subject(name="Subject", phase=phase)
    sqlite_session.add(subject)
    sqlite_session.flush()
    sqlite_session.add(Topic(name="Invalid status", subject=subject, status="done"))

    with pytest.raises(IntegrityError):
        sqlite_session.flush()

    sqlite_session.rollback()
