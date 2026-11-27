from datetime import date, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.database.session import get_db
from app.main import create_app
from app.auth.dependencies import require_authenticated_request
from app.models import Phase, StudySession, Subject, Topic
from app.services.dashboard import get_dashboard_summary


@pytest.fixture
def study_client(sqlite_session):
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
def study_catalog(sqlite_session):
    phase = Phase(name="Study phase", display_order=1, duration_weeks=4)
    other_phase = Phase(name="Other phase", display_order=2, duration_weeks=4)
    subject = Subject(name="Python", phase=phase)
    other_subject = Subject(name="Math", phase=other_phase)
    topic = Topic(name="Functions", subject=subject)
    other_topic = Topic(name="Algebra", subject=other_subject)
    sqlite_session.add_all([topic, other_topic])
    sqlite_session.flush()
    return {
        "subject": subject,
        "other_subject": other_subject,
        "topic": topic,
        "other_topic": other_topic,
    }


def session_payload(catalog, **overrides):
    payload = {
        "subject_id": str(catalog["subject"].id),
        "topic_id": str(catalog["topic"].id),
        "title": "Learning functions",
        "activity_type": "theory",
        "study_date": "2026-11-27",
        "start_time": "09:00:00",
        "end_time": "09:45:00",
        "planned_minutes": 60,
        "actual_minutes": 45,
        "notes": "Practiced function definitions",
        "difficulty": "medium",
        "productivity": 4,
    }
    return {**payload, **overrides}


def test_study_session_crud_and_individual_retrieval(
    study_client, study_catalog
):
    created = study_client.post(
        "/api/v1/study-sessions",
        json=session_payload(study_catalog),
    )

    assert created.status_code == 201
    record = created.json()["data"]
    assert record["subject_name"] == "Python"
    assert record["topic_name"] == "Functions"
    assert record["title"] == "Learning functions"
    assert record["actual_minutes"] == 45

    loaded = study_client.get(f"/api/v1/study-sessions/{record['id']}")
    assert loaded.status_code == 200
    assert loaded.json()["data"]["id"] == record["id"]

    invalid_time = study_client.patch(
        f"/api/v1/study-sessions/{record['id']}",
        json={"end_time": "08:00:00"},
    )
    assert invalid_time.status_code == 422
    missing_subject = study_client.patch(
        f"/api/v1/study-sessions/{record['id']}",
        json={"subject_id": str(uuid4())},
    )
    assert missing_subject.status_code == 404
    mismatched_topic = study_client.patch(
        f"/api/v1/study-sessions/{record['id']}",
        json={"topic_id": str(study_catalog["other_topic"].id)},
    )
    assert mismatched_topic.status_code == 422

    updated = study_client.patch(
        f"/api/v1/study-sessions/{record['id']}",
        json={"title": "Updated session", "end_time": "10:00:00"},
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["title"] == "Updated session"
    assert updated.json()["data"]["end_time"] == "10:00:00"

    deleted = study_client.delete(f"/api/v1/study-sessions/{record['id']}")
    assert deleted.status_code == 204
    assert study_client.get(f"/api/v1/study-sessions/{record['id']}").status_code == 404


def test_study_session_routes_are_documented(study_client):
    schema = study_client.get("/openapi.json").json()

    for path in (
        "/api/v1/study-sessions",
        "/api/v1/study-sessions/today",
        "/api/v1/study-sessions/summary",
        "/api/v1/study-sessions/{session_id}",
    ):
        assert path in schema["paths"]


def test_list_search_filters_and_sorting(study_client, study_catalog):
    study_client.post(
        "/api/v1/study-sessions",
        json=session_payload(study_catalog, actual_minutes=20, notes="searchable note"),
    )
    study_client.post(
        "/api/v1/study-sessions",
        json=session_payload(
            study_catalog,
            title="Project work",
            activity_type="projects",
            difficulty="hard",
            study_date="2026-11-26",
            actual_minutes=90,
        ),
    )

    filtered = study_client.get(
        "/api/v1/study-sessions",
        params={
            "date_from": "2026-11-26",
            "date_to": "2026-11-27",
            "subject_id": str(study_catalog["subject"].id),
            "activity_type": "projects",
            "difficulty": "hard",
            "search": "Project",
        },
    )
    assert filtered.status_code == 200
    assert filtered.json()["data"]["total"] == 1
    assert filtered.json()["data"]["items"][0]["title"] == "Project work"

    by_duration = study_client.get(
        "/api/v1/study-sessions",
        params={"sort": "longest"},
    ).json()["data"]["items"]
    assert [item["actual_minutes"] for item in by_duration] == [90, 20]


@pytest.mark.parametrize(
    "overrides",
    [
        {"planned_minutes": -1},
        {"actual_minutes": -1},
        {"planned_minutes": 1441},
        {"productivity": 6},
        {"start_time": "12:00:00", "end_time": "11:00:00"},
        {"start_time": "09:00:00", "end_time": "09:00:00"},
        {"title": "   "},
    ],
)
def test_invalid_session_values_return_validation_error(
    study_client, study_catalog, overrides
):
    response = study_client.post(
        "/api/v1/study-sessions",
        json=session_payload(study_catalog, **overrides),
    )

    assert response.status_code == 422


def test_invalid_subject_topic_and_topic_subject_pair_are_rejected(
    study_client, study_catalog
):
    missing_subject = study_client.post(
        "/api/v1/study-sessions",
        json=session_payload(study_catalog, subject_id=str(uuid4())),
    )
    assert missing_subject.status_code == 404

    missing_topic = study_client.post(
        "/api/v1/study-sessions",
        json=session_payload(study_catalog, topic_id=str(uuid4())),
    )
    assert missing_topic.status_code == 404

    mismatch = study_client.post(
        "/api/v1/study-sessions",
        json=session_payload(
            study_catalog,
            subject_id=str(study_catalog["subject"].id),
            topic_id=str(study_catalog["other_topic"].id),
        ),
    )
    assert mismatch.status_code == 422


def test_today_summary_and_date_range_summary_use_saved_records(
    study_client, study_catalog
):
    today_date = date.today()
    study_client.post(
        "/api/v1/study-sessions",
        json=session_payload(
            study_catalog,
            study_date=today_date.isoformat(),
            planned_minutes=60,
            actual_minutes=45,
        ),
    )
    study_client.post(
        "/api/v1/study-sessions",
        json=session_payload(
            study_catalog,
            title="Research",
            activity_type="research",
            topic_id=None,
            study_date=(today_date - timedelta(days=1)).isoformat(),
            planned_minutes=30,
            actual_minutes=20,
        ),
    )

    today = study_client.get("/api/v1/study-sessions/today").json()["data"]
    assert len(today) == 1
    assert today[0]["title"] == "Learning functions"

    daily = study_client.get(
        "/api/v1/study-sessions/summary",
        params={
            "start_date": today_date.isoformat(),
            "end_date": today_date.isoformat(),
        },
    ).json()["data"]
    assert daily["session_count"] == 1
    assert daily["planned_minutes"] == 60
    assert daily["actual_minutes"] == 45
    assert daily["difference_minutes"] == -15
    assert daily["subjects_studied"][0]["subject_name"] == "Python"
    assert daily["activity_types"][0]["activity_type"] == "theory"

    date_range = study_client.get(
        "/api/v1/study-sessions",
        params={
            "date_from": (today_date - timedelta(days=1)).isoformat(),
            "date_to": today_date.isoformat(),
        },
    ).json()["data"]
    assert date_range["total"] == 2


def test_empty_summary_and_reversed_dates(study_client):
    empty = study_client.get(
        "/api/v1/study-sessions/summary",
        params={"start_date": "2026-11-27", "end_date": "2026-11-27"},
    )
    assert empty.status_code == 200
    assert empty.json()["data"]["session_count"] == 0
    assert empty.json()["data"]["subjects_studied"] == []

    reversed_dates = study_client.get(
        "/api/v1/study-sessions/summary",
        params={"start_date": "2026-11-28", "end_date": "2026-11-27"},
    )
    assert reversed_dates.status_code == 422


def test_timer_idempotency_prevents_duplicate_session_creation(
    study_client, study_catalog, sqlite_session
):
    idempotency_key = str(uuid4())
    payload = session_payload(study_catalog)
    first = study_client.post(
        "/api/v1/study-sessions",
        json=payload,
        headers={"Idempotency-Key": idempotency_key},
    )
    repeated = study_client.post(
        "/api/v1/study-sessions",
        json=payload,
        headers={"Idempotency-Key": idempotency_key},
    )

    assert first.status_code == repeated.status_code == 201
    assert first.json()["data"]["id"] == repeated.json()["data"]["id"]
    assert sqlite_session.query(StudySession).count() == 1

    conflict = study_client.post(
        "/api/v1/study-sessions",
        json=session_payload(study_catalog, title="Different payload"),
        headers={"Idempotency-Key": idempotency_key},
    )
    assert conflict.status_code == 409


def test_study_sessions_change_time_statistics_not_syllabus_progress(
    sqlite_session, study_catalog
):
    study_catalog["topic"].status = "completed"
    sqlite_session.add(
        StudySession(
            subject=study_catalog["subject"],
            topic=study_catalog["topic"],
            title="One completed topic",
            study_date=date(2026, 11, 27),
            activity_type="theory",
            planned_minutes=60,
            actual_minutes=45,
            status="completed",
        )
    )

    summary = get_dashboard_summary(sqlite_session, date(2026, 11, 27))

    assert summary.overview.total_topics == 2
    assert summary.overview.completed_topics == 1
    assert summary.overview.overall_progress_percent == 50
    assert summary.today.planned_minutes == 60
    assert summary.today.actual_minutes == 45
    assert summary.weekly.actual_minutes == 45
    assert summary.monthly.actual_minutes == 45
