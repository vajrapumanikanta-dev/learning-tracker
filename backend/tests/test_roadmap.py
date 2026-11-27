from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.database.session import get_db
from app.main import create_app
from app.auth.dependencies import require_authenticated_request


@pytest.fixture
def roadmap_client(sqlite_session):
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


def create_phase(client, name="Phase One", display_order=1):
    response = client.post(
        "/api/v1/phases",
        json={
            "name": name,
            "display_order": display_order,
            "duration_weeks": 6,
        },
    )
    assert response.status_code == 201
    return response.json()["data"]


def create_subject(client, phase_id, name="Python"):
    response = client.post(
        "/api/v1/subjects",
        json={"phase_id": phase_id, "name": name},
    )
    assert response.status_code == 201
    return response.json()["data"]


def create_topic(client, subject_id, name="Fundamentals", **values):
    response = client.post(
        "/api/v1/topics",
        json={"subject_id": subject_id, "name": name, **values},
    )
    assert response.status_code == 201
    return response.json()["data"]


def test_roadmap_crud_updates_dashboard_progress(roadmap_client):
    phase = create_phase(roadmap_client)
    phase_id = phase["id"]
    phase_update = roadmap_client.patch(
        f"/api/v1/phases/{phase_id}",
        json={"description": "Foundation phase", "status": "in_progress"},
    )
    assert phase_update.status_code == 200
    assert phase_update.json()["data"]["description"] == "Foundation phase"
    assert roadmap_client.get(f"/api/v1/phases/{phase_id}").status_code == 200

    week_response = roadmap_client.post(
        "/api/v1/weeks",
        json={
            "phase_id": phase_id,
            "week_number": 1,
            "title": "Python basics",
            "goal": "Build core language skills",
        },
    )
    assert week_response.status_code == 201
    week = week_response.json()["data"]
    assert roadmap_client.patch(
        f"/api/v1/weeks/{week['id']}", json={"goal": "Practice Python"}
    ).json()["data"]["goal"] == "Practice Python"

    subject_response = roadmap_client.post(
        "/api/v1/subjects",
        json={
            "phase_id": phase_id,
            "name": "Python",
            "week_ids": [week["id"]],
        },
    )
    assert subject_response.status_code == 201
    subject = subject_response.json()["data"]
    assert subject["week_ids"] == [week["id"]]
    assert roadmap_client.get(
        f"/api/v1/subjects?phase_id={phase_id}&week_id={week['id']}"
    ).json()["data"]["total"] == 1

    topic = create_topic(
        roadmap_client,
        subject["id"],
        difficulty="beginner",
        priority="high",
        estimated_minutes=90,
    )
    subtopic_response = roadmap_client.post(
        "/api/v1/subtopics",
        json={"topic_id": topic["id"], "name": "Variables"},
    )
    assert subtopic_response.status_code == 201
    subtopic = subtopic_response.json()["data"]
    assert roadmap_client.patch(
        f"/api/v1/subtopics/{subtopic['id']}", json={"status": "completed"}
    ).json()["data"]["status"] == "completed"

    resource_response = roadmap_client.post(
        "/api/v1/learning-resources",
        json={
            "topic_id": topic["id"],
            "title": "Python reference",
            "url": "https://example.test/python",
            "resource_type": "documentation",
        },
    )
    assert resource_response.status_code == 201
    resource = resource_response.json()["data"]
    assert roadmap_client.patch(
        f"/api/v1/learning-resources/{resource['id']}",
        json={"title": "Official Python reference"},
    ).json()["data"]["title"] == "Official Python reference"

    topic_update = roadmap_client.patch(
        f"/api/v1/topics/{topic['id']}", json={"status": "completed"}
    )
    assert topic_update.status_code == 200
    summary = roadmap_client.get("/api/v1/dashboard/summary").json()["data"]
    assert summary["overview"]["total_topics"] == 1
    assert summary["overview"]["completed_topics"] == 1
    assert summary["overview"]["overall_progress_percent"] == 100

    assert roadmap_client.get(
        f"/api/v1/topics?subject_id={subject['id']}&difficulty=beginner&priority=high"
    ).json()["data"]["total"] == 1
    assert roadmap_client.get(
        f"/api/v1/subtopics?topic_id={topic['id']}&status=completed"
    ).json()["data"]["total"] == 1
    assert roadmap_client.get(
        f"/api/v1/learning-resources?topic_id={topic['id']}&resource_type=documentation"
    ).json()["data"]["total"] == 1


def test_relationship_and_duplicate_validation_returns_client_errors(roadmap_client):
    first_phase = create_phase(roadmap_client, "Phase One", 1)
    second_phase = create_phase(roadmap_client, "Phase Two", 2)
    duplicate_phase_name = roadmap_client.post(
        "/api/v1/phases",
        json={"name": "Phase One", "display_order": 3, "duration_weeks": 2},
    )
    assert duplicate_phase_name.status_code == 409

    week_payload = {
        "phase_id": first_phase["id"],
        "week_number": 1,
        "title": "Week one",
    }
    assert roadmap_client.post("/api/v1/weeks", json=week_payload).status_code == 201
    assert roadmap_client.post("/api/v1/weeks", json=week_payload).status_code == 409

    other_week = roadmap_client.post(
        "/api/v1/weeks",
        json={
            "phase_id": second_phase["id"],
            "week_number": 2,
            "title": "Week two",
        },
    ).json()["data"]
    invalid_subject = roadmap_client.post(
        "/api/v1/subjects",
        json={
            "phase_id": first_phase["id"],
            "name": "Mismatched subject",
            "week_ids": [other_week["id"]],
        },
    )
    assert invalid_subject.status_code == 422

    subject = create_subject(roadmap_client, first_phase["id"])
    duplicate_subject = roadmap_client.post(
        "/api/v1/subjects",
        json={"phase_id": first_phase["id"], "name": "Python"},
    )
    assert duplicate_subject.status_code == 409

    topic = create_topic(roadmap_client, subject["id"])
    duplicate_topic = roadmap_client.post(
        "/api/v1/topics",
        json={"subject_id": subject["id"], "name": "Fundamentals"},
    )
    assert duplicate_topic.status_code == 409

    resource_payload = {
        "topic_id": topic["id"],
        "title": "Learning reference",
        "url": "https://example.test/learning",
        "resource_type": "article",
    }
    assert roadmap_client.post(
        "/api/v1/learning-resources", json=resource_payload
    ).status_code == 201
    assert roadmap_client.post(
        "/api/v1/learning-resources", json=resource_payload
    ).status_code == 409

    invalid_url = roadmap_client.post(
        "/api/v1/learning-resources",
        json={
            "topic_id": topic["id"],
            "title": "Malformed URL",
            "url": "not a URL",
            "resource_type": "article",
        },
    )
    assert invalid_url.status_code == 422

    missing_parent = roadmap_client.post(
        "/api/v1/topics",
        json={"subject_id": str(uuid4()), "name": "No subject"},
    )
    assert missing_parent.status_code == 404

    invalid_resource = roadmap_client.post(
        "/api/v1/learning-resources",
        json={
            "title": "Ambiguous parent",
            "url": "https://example.test/resource",
            "resource_type": "article",
        },
    )
    assert invalid_resource.status_code == 422


def test_search_filter_and_pagination_are_applied(roadmap_client):
    phase = create_phase(roadmap_client)
    subject = create_subject(roadmap_client, phase["id"], "Machine Learning")
    create_topic(
        roadmap_client,
        subject["id"],
        "Linear regression",
        difficulty="beginner",
        status="completed",
    )
    create_topic(
        roadmap_client,
        subject["id"],
        "Decision trees",
        difficulty="intermediate",
    )

    result = roadmap_client.get(
        f"/api/v1/topics?subject_id={subject['id']}&status=completed"
        "&search=linear&page=1&page_size=1"
    )
    assert result.status_code == 200
    payload = result.json()["data"]
    assert payload["total"] == 1
    assert payload["page"] == 1
    assert payload["page_size"] == 1
    assert payload["items"][0]["name"] == "Linear regression"

    invalid_page = roadmap_client.get("/api/v1/phases?page=0")
    assert invalid_page.status_code == 422


def test_roadmap_crud_routes_are_documented(roadmap_client):
    schema = roadmap_client.get("/openapi.json").json()

    assert "/api/v1/phases" in schema["paths"]
    assert "get" in schema["paths"]["/api/v1/phases"]
    assert "post" in schema["paths"]["/api/v1/phases"]
    assert "patch" in schema["paths"]["/api/v1/topics/{topic_id}"]
    assert "delete" in schema["paths"]["/api/v1/learning-resources/{resource_id}"]


def test_deletion_blocks_linked_records_but_allows_explicit_leaf_cleanup(
    roadmap_client,
):
    phase = create_phase(roadmap_client)
    week = roadmap_client.post(
        "/api/v1/weeks",
        json={"phase_id": phase["id"], "week_number": 1, "title": "Week one"},
    ).json()["data"]
    subject = roadmap_client.post(
        "/api/v1/subjects",
        json={
            "phase_id": phase["id"],
            "name": "Python",
            "week_ids": [week["id"]],
        },
    ).json()["data"]
    topic = create_topic(roadmap_client, subject["id"])
    subtopic = roadmap_client.post(
        "/api/v1/subtopics",
        json={"topic_id": topic["id"], "name": "Variables"},
    ).json()["data"]
    resource = roadmap_client.post(
        "/api/v1/learning-resources",
        json={
            "topic_id": topic["id"],
            "title": "Reference",
            "url": "https://example.test/reference",
            "resource_type": "article",
        },
    ).json()["data"]

    assert roadmap_client.delete(f"/api/v1/phases/{phase['id']}").status_code == 409
    assert roadmap_client.delete(f"/api/v1/weeks/{week['id']}").status_code == 409
    assert roadmap_client.delete(f"/api/v1/subjects/{subject['id']}").status_code == 409
    assert roadmap_client.delete(f"/api/v1/topics/{topic['id']}").status_code == 409

    assert roadmap_client.delete(
        f"/api/v1/subtopics/{subtopic['id']}"
    ).status_code == 204
    assert roadmap_client.delete(
        f"/api/v1/learning-resources/{resource['id']}"
    ).status_code == 204
    assert roadmap_client.delete(f"/api/v1/topics/{topic['id']}").status_code == 204
    assert roadmap_client.patch(
        f"/api/v1/subjects/{subject['id']}", json={"week_ids": []}
    ).status_code == 200
    assert roadmap_client.delete(f"/api/v1/subjects/{subject['id']}").status_code == 204
    assert roadmap_client.delete(f"/api/v1/weeks/{week['id']}").status_code == 204
    assert roadmap_client.delete(f"/api/v1/phases/{phase['id']}").status_code == 204
