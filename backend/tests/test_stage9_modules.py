from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event

from app.database.session import get_db
from app.main import create_app
from app.auth.dependencies import require_authenticated_request
from app.models import Assignment, Notification, Phase, StudySession, Subject, Topic
from app.services.analytics import get_learning_analytics
from app.services.calendar import get_calendar_events
from app.services.notifications import list_notifications


@pytest.fixture
def stage9_client(sqlite_session):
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


@pytest.fixture
def subject_and_topic(sqlite_session):
    phase = Phase(name="Stage 9 Phase", display_order=1, duration_weeks=4)
    subject = Subject(name="Stage 9 Subject", phase=phase)
    other_subject = Subject(name="Other Subject", phase=phase)
    topic = Topic(name="Stage 9 Topic", subject=subject)
    sqlite_session.add_all([subject, other_subject, topic])
    sqlite_session.flush()
    return subject, other_subject, topic


def test_revision_crud_filters_and_status_do_not_change_topic_progress(
    stage9_client,
    subject_and_topic,
):
    subject, _, topic = subject_and_topic
    response = stage9_client.post(
        "/api/v1/revisions",
        json={
            "title": "Review vectors",
            "subject_id": str(subject.id),
            "topic_id": str(topic.id),
            "scheduled_date": "2026-04-15",
            "priority": "high",
        },
    )
    assert response.status_code == 201
    revision = response.json()["data"]
    assert revision["status"] == "pending"
    assert revision["topic_name"] == "Stage 9 Topic"

    response = stage9_client.patch(
        f"/api/v1/revisions/{revision['id']}",
        json={"status": "completed"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["completed_at"] is not None
    assert topic.status == "not_started"

    response = stage9_client.get(
        "/api/v1/revisions",
        params={"status": "completed", "subject_id": str(subject.id)},
    )
    assert response.status_code == 200
    assert response.json()["data"]["total"] == 1

    response = stage9_client.delete(f"/api/v1/revisions/{revision['id']}")
    assert response.status_code == 204
    assert stage9_client.get(f"/api/v1/revisions/{revision['id']}").status_code == 404


def test_revision_rejects_topic_from_another_subject(
    stage9_client,
    subject_and_topic,
):
    _, other_subject, topic = subject_and_topic
    response = stage9_client.post(
        "/api/v1/revisions",
        json={
            "title": "Mismatched revision",
            "subject_id": str(other_subject.id),
            "topic_id": str(topic.id),
            "scheduled_date": "2026-04-15",
        },
    )
    assert response.status_code == 422


def test_subject_cannot_be_deleted_while_revision_history_exists(
    stage9_client,
    sqlite_session,
):
    phase = Phase(name="Revision-only phase", display_order=1, duration_weeks=1)
    subject = Subject(name="Revision-only subject", phase=phase)
    sqlite_session.add(subject)
    sqlite_session.flush()
    response = stage9_client.post(
        "/api/v1/revisions",
        json={
            "title": "Keep this revision",
            "subject_id": str(subject.id),
            "scheduled_date": "2026-04-15",
        },
    )
    assert response.status_code == 201

    response = stage9_client.delete(f"/api/v1/subjects/{subject.id}")
    assert response.status_code == 409
    assert sqlite_session.get(Subject, subject.id) is not None


def test_assignment_crud_status_validation_and_overdue_filter(
    stage9_client,
    subject_and_topic,
):
    subject, _, topic = subject_and_topic
    mismatch = stage9_client.post(
        "/api/v1/assignments",
        json={
            "title": "Mismatched assignment",
            "subject_id": str(subject_and_topic[1].id),
            "topic_id": str(topic.id),
        },
    )
    assert mismatch.status_code == 422

    response = stage9_client.post(
        "/api/v1/assignments",
        json={
            "title": "Complete vector exercise",
            "subject_id": str(subject.id),
            "topic_id": str(topic.id),
            "assigned_date": "2026-04-10",
            "due_date": "2026-04-20",
            "estimated_minutes": 60,
            "notes": "Focus on projections",
        },
    )
    assert response.status_code == 201
    assignment = response.json()["data"]
    assert assignment["notes"] == "Focus on projections"
    assert assignment["status"] == "not_started"

    response = stage9_client.patch(
        f"/api/v1/assignments/{assignment['id']}",
        json={"status": "completed", "actual_minutes": 50},
    )
    assert response.status_code == 200
    assert response.json()["data"]["completed_at"] is not None
    assert topic.status == "not_started"
    assert stage9_client.get("/api/v1/assignments/summary").json()["data"][
        "completed_count"
    ] == 1

    response = stage9_client.post(
        "/api/v1/assignments",
        json={
            "title": "Invalid estimate",
            "subject_id": str(subject.id),
            "estimated_minutes": -1,
        },
    )
    assert response.status_code == 422

    response = stage9_client.post(
        "/api/v1/assignments",
        json={
            "title": "Invalid date range",
            "subject_id": str(subject.id),
            "assigned_date": "2026-04-20",
            "due_date": "2026-04-19",
        },
    )
    assert response.status_code == 422

    response = stage9_client.delete(f"/api/v1/assignments/{assignment['id']}")
    assert response.status_code == 204


def test_calendar_aggregates_existing_records_without_duplicate_event_model(
    sqlite_session,
    subject_and_topic,
):
    subject, _, topic = subject_and_topic
    day = date(2026, 4, 15)
    sqlite_session.add_all(
        [
            StudySession(
                subject=subject,
                topic=topic,
                title="Read vectors",
                study_date=day,
                activity_type="theory",
                planned_minutes=30,
                actual_minutes=20,
                status="completed",
            ),
            Assignment(
                subject=subject,
                topic=topic,
                title="Vector assignment",
                due_date=day,
            ),
        ]
    )
    sqlite_session.flush()
    response = get_calendar_events(sqlite_session, day, day)
    assert [event.event_type for event in response.events] == [
        "assignment",
        "study_session",
    ]
    assert response.assignment_count == 1
    assert response.study_session_count == 1
    assert response.revision_count == 0


def test_analytics_empty_and_real_data_keeps_syllabus_separate(
    sqlite_session,
    subject_and_topic,
):
    subject, _, topic = subject_and_topic
    start = date.today() - timedelta(days=2)
    end = date.today()
    empty = get_learning_analytics(sqlite_session, start, end)
    assert empty.summary.total_actual_minutes == 0
    assert empty.summary.average_daily_study_minutes == 0
    assert len(empty.daily) == 3

    topic.status = "completed"
    sqlite_session.add(
        StudySession(
            subject=subject,
            topic=topic,
            title="Practice",
            study_date=end,
            activity_type="practical_coding",
            planned_minutes=45,
            actual_minutes=30,
            status="completed",
        )
    )
    sqlite_session.flush()
    result = get_learning_analytics(sqlite_session, start, end)
    assert result.summary.total_actual_minutes == 30
    assert result.summary.total_planned_minutes == 45
    assert result.summary.average_daily_study_minutes == 10
    subject_result = next(
        item for item in result.subjects if item.subject_id == subject.id
    )
    assert subject_result.completion_percent == 100
    assert result.activities[1].actual_minutes == 30


def test_analytics_streaks_use_positive_actual_time_and_selected_date_range(
    sqlite_session,
    subject_and_topic,
):
    subject, _, _ = subject_and_topic
    today = date.today()
    session_values = [
        (today, 20),
        (today - timedelta(days=1), 10),
        (today - timedelta(days=2), 0),
        (today - timedelta(days=3), 25),
        (today - timedelta(days=4), 15),
        (today - timedelta(days=10), 100),
    ]
    sqlite_session.add_all(
        [
            StudySession(
                subject=subject,
                title=f"Streak session {index}",
                study_date=study_date,
                activity_type="theory",
                planned_minutes=30,
                actual_minutes=actual_minutes,
            )
            for index, (study_date, actual_minutes) in enumerate(session_values)
        ]
    )
    sqlite_session.flush()

    result = get_learning_analytics(
        sqlite_session,
        today - timedelta(days=4),
        today,
    )

    assert result.summary.current_streak_days == 2
    assert result.summary.longest_streak_days == 2
    assert result.summary.active_study_days == 4
    assert result.summary.average_daily_study_minutes == 14


def test_notifications_are_idempotent_readable_and_dismissible(
    stage9_client,
    sqlite_session,
    subject_and_topic,
):
    subject, _, _ = subject_and_topic
    due = date.today()
    assignment = Assignment(
        subject=subject,
        title="Due today",
        due_date=due,
        status="not_started",
    )
    sqlite_session.add(assignment)
    sqlite_session.commit()
    first = stage9_client.get("/api/v1/notifications").json()["data"]
    second = stage9_client.get("/api/v1/notifications").json()["data"]
    assert first["unread_count"] == 1
    assert len(first["items"]) == 1
    assert second["unread_count"] == 1
    notification_id = first["items"][0]["id"]
    assert stage9_client.patch(
        f"/api/v1/notifications/{notification_id}/read"
    ).status_code == 200
    assert stage9_client.get("/api/v1/notifications").json()["data"]["unread_count"] == 0
    assert stage9_client.patch(
        f"/api/v1/notifications/{notification_id}/dismiss"
    ).status_code == 204
    assert stage9_client.get("/api/v1/notifications").json()["data"]["items"] == []


def test_notification_sync_skips_dismissed_history_but_dismisses_stale_active_items(
    sqlite_session,
):
    today = date.today()
    dismissed_id = uuid4()
    active_id = uuid4()
    sqlite_session.add_all(
        [
            Notification(
                id=dismissed_id,
                category="assignment_due",
                title="Old dismissed reminder",
                message="No longer relevant",
                source_type="assignment",
                source_id=uuid4(),
                due_date=today - timedelta(days=30),
                dismissed_at=datetime.now(timezone.utc),
            ),
            Notification(
                id=active_id,
                category="assignment_due",
                title="Stale active reminder",
                message="No longer relevant",
                source_type="assignment",
                source_id=uuid4(),
                due_date=today - timedelta(days=30),
            ),
        ]
    )
    sqlite_session.flush()
    sqlite_session.expunge_all()

    loaded_notifications = []

    def track_loaded(_session, instance):
        if isinstance(instance, Notification):
            loaded_notifications.append(instance.id)

    event.listen(sqlite_session, "loaded_as_persistent", track_loaded)
    try:
        result = list_notifications(sqlite_session, today=today)
    finally:
        event.remove(sqlite_session, "loaded_as_persistent", track_loaded)

    assert result.items == []
    assert loaded_notifications == [active_id]
    stale_active = sqlite_session.get(Notification, active_id)
    assert stale_active is not None
    assert stale_active.dismissed_at is not None


def test_openapi_documents_stage9_routes(stage9_client):
    paths = stage9_client.get("/openapi.json").json()["paths"]
    assert "/api/v1/revisions" in paths
    assert "/api/v1/assignments" in paths
    assert "/api/v1/calendar/events" in paths
    assert "/api/v1/analytics" in paths
    assert "/api/v1/notifications" in paths
