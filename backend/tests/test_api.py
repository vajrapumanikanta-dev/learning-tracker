import json
import logging
from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import JsonFormatter
from app.database import session as database_session
from app.database.session import get_db
from app.main import create_app


def test_health_cors_swagger_and_openapi():
    application = create_app()

    class ValidationPayload(BaseModel):
        count: int

    @application.post("/_validation-probe")
    def validation_probe(payload: ValidationPayload):
        return payload

    with TestClient(application) as client:
        response = client.get(
            "/api/v1/health",
            headers={"Origin": "http://localhost:5173"},
        )
        assert response.status_code == 200
        assert response.json()["data"] == {"status": "ok"}
        assert response.headers["access-control-allow-origin"] == (
            "http://localhost:5173"
        )
        assert response.headers["access-control-allow-credentials"] == "true"
        preflight = client.options(
            "/api/v1/study-sessions",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": (
                    "content-type,idempotency-key,x-csrf-token"
                ),
            },
        )
        assert preflight.status_code == 200
        assert "idempotency-key" in preflight.headers[
            "access-control-allow-headers"
        ].lower()
        assert "x-csrf-token" in preflight.headers[
            "access-control-allow-headers"
        ].lower()

        assert client.get("/docs").status_code == 200
        openapi = client.get("/openapi.json").json()
        assert openapi["info"]["title"] == "Learning Tracker API"
        assert "/api/v1/health" in openapi["paths"]
        assert "/api/v1/ready" in openapi["paths"]
        assert openapi["paths"]["/_validation-probe"]["post"]["responses"]["422"][
            "content"
        ]["application/json"]["schema"]["$ref"] == (
            "#/components/schemas/ErrorResponse"
        )


def test_database_readiness():
    with TestClient(create_app()) as client:
        response = client.get("/api/v1/ready")

    assert response.status_code == 200
    assert response.json()["data"] == {"status": "ready"}


def test_production_configuration_hides_docs_and_restricts_origins_and_hosts(
    monkeypatch,
):
    production_settings = Settings(
        _env_file=None,
        app_env="production",
        frontend_origin="http://localhost",
        trusted_hosts="localhost,127.0.0.1",
    )
    monkeypatch.setattr("app.main.settings", production_settings)

    with TestClient(create_app(), base_url="http://localhost") as client:
        assert client.get("/docs").status_code == 404
        assert client.get("/redoc").status_code == 404
        assert client.get("/openapi.json").status_code == 404

        rejected_host = client.get(
            "/api/v1/health",
            headers={"Host": "untrusted.example"},
        )
        assert rejected_host.status_code == 400

        allowed_origin = client.get(
            "/api/v1/health",
            headers={"Host": "localhost", "Origin": "http://localhost"},
        )
        assert allowed_origin.status_code == 200
        assert allowed_origin.headers["access-control-allow-origin"] == (
            "http://localhost"
        )

        rejected_origin = client.get(
            "/api/v1/health",
            headers={"Host": "localhost", "Origin": "http://untrusted.example"},
        )
        assert rejected_origin.status_code == 200
        assert "access-control-allow-origin" not in rejected_origin.headers


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("frontend_origin", "*"),
        ("frontend_origin", "javascript://example"),
        ("trusted_hosts", "*"),
        ("trusted_hosts", "https://example.com"),
    ],
)
def test_settings_reject_permissive_or_malformed_origins_and_hosts(field, value):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **{field: value})


def test_database_readiness_returns_service_unavailable():
    application = create_app()
    failed_session = Mock()
    failed_session.execute.side_effect = SQLAlchemyError("database unavailable")

    def override_get_db():
        yield failed_session

    application.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(application) as client:
            response = client.get("/api/v1/ready")
    finally:
        application.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "http_error"
    assert "database unavailable" not in response.text


def test_database_dependency_closes_session(monkeypatch):
    class SessionContext:
        exited = False

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            self.exited = True

    fake_session = SessionContext()
    monkeypatch.setattr(database_session, "SessionLocal", lambda: fake_session)
    dependency = get_db()

    assert next(dependency) is fake_session
    with pytest.raises(StopIteration):
        next(dependency)
    assert fake_session.exited


def test_validation_and_unexpected_errors_use_standard_response():
    class Payload(BaseModel):
        count: int

    application = FastAPI()
    register_exception_handlers(application)

    @application.post("/validation")
    def validate_payload(payload: Payload):
        return payload

    @application.get("/failure")
    def fail():
        raise RuntimeError("internal detail")

    with TestClient(application, raise_server_exceptions=False) as client:
        invalid_response = client.post("/validation", json={"count": "invalid"})
        failure_response = client.get("/failure")

    assert invalid_response.status_code == 422
    assert invalid_response.json()["error"]["code"] == "validation_error"
    assert invalid_response.json()["error"]["details"][0]["location"] == [
        "body",
        "count",
    ]
    assert "input" not in invalid_response.json()["error"]["details"][0]

    assert failure_response.status_code == 500
    assert failure_response.json()["error"]["code"] == "internal_server_error"
    assert "internal detail" not in failure_response.text


def test_structured_logging_is_json_and_excludes_unapproved_fields():
    record = logging.LogRecord(
        "learning_tracker",
        logging.INFO,
        __file__,
        1,
        "API started",
        (),
        None,
    )
    record.event = "application.startup"
    record.password = "must-not-be-serialized"

    output = JsonFormatter().format(record)
    payload = json.loads(output)

    assert payload["event"] == "application.startup"
    assert payload["message"] == "API started"
    assert "password" not in payload
    assert "must-not-be-serialized" not in output
