from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.auth.security import hash_password, login_rate_limiter, session_token_hash
from app.core.config import settings
from app.database.session import get_db
from app.main import create_app
from app.models.auth import AuthSession, AuthUser

TEST_USERNAME = "learning.owner"
TEST_PASSWORD = "correct-horse-battery-staple"


@pytest.fixture
def auth_client(sqlite_session):
    sqlite_session.add(
        AuthUser(
            id=1,
            username=TEST_USERNAME,
            password_hash=hash_password(TEST_PASSWORD),
        )
    )
    sqlite_session.flush()
    application = create_app()

    def override_get_db():
        yield sqlite_session

    application.dependency_overrides[get_db] = override_get_db
    login_rate_limiter.reset("testclient")
    try:
        with TestClient(application, base_url="https://testserver") as client:
            yield client
    finally:
        login_rate_limiter.reset("testclient")
        application.dependency_overrides.clear()


def test_login_uses_argon2id_cookie_and_protects_private_apis(
    auth_client,
    sqlite_session,
):
    response = auth_client.post(
        "/api/v1/auth/login",
        json={"username": TEST_USERNAME, "password": TEST_PASSWORD},
    )

    assert response.status_code == 200
    assert response.json()["data"]["username"] == TEST_USERNAME
    assert TEST_PASSWORD not in response.text
    assert sqlite_session.get(AuthUser, 1).password_hash.startswith("$argon2id$")
    cookie_header = response.headers["set-cookie"].lower()
    assert "httponly" in cookie_header
    assert "samesite=lax" in cookie_header
    assert ("secure" in cookie_header) is settings.session_cookie_secure
    assert settings.session_cookie_name in cookie_header

    assert auth_client.get("/api/v1/auth/me").status_code == 200
    assert auth_client.get("/api/v1/dashboard/summary").status_code == 200


def test_invalid_credentials_have_the_same_response(auth_client):
    wrong_password = auth_client.post(
        "/api/v1/auth/login",
        json={"username": TEST_USERNAME, "password": "incorrect-password"},
    )
    unknown_user = auth_client.post(
        "/api/v1/auth/login",
        json={"username": "not.the.owner", "password": "incorrect-password"},
    )

    assert wrong_password.status_code == unknown_user.status_code == 401
    assert wrong_password.json() == unknown_user.json()
    assert TEST_PASSWORD not in wrong_password.text


def test_private_api_and_registration_are_not_public(auth_client):
    response = auth_client.get("/api/v1/phases")

    assert response.status_code == 401
    assert auth_client.post("/api/v1/auth/register", json={}).status_code == 404


def test_expired_session_is_rejected(auth_client, sqlite_session):
    expired_token = "expired-test-session"
    sqlite_session.add(
        AuthSession(
            user_id=1,
            token_hash=session_token_hash(expired_token),
            expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
        )
    )
    sqlite_session.flush()
    auth_client.cookies.set(settings.session_cookie_name, expired_token)

    response = auth_client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_csrf_validation_and_logout_revoke_session(auth_client):
    login = auth_client.post(
        "/api/v1/auth/login",
        json={"username": TEST_USERNAME, "password": TEST_PASSWORD},
    )
    assert login.status_code == 200

    missing_token = auth_client.post("/api/v1/auth/logout")
    assert missing_token.status_code == 403
    blocked_write = auth_client.post(
        "/api/v1/phases",
        json={"name": "Protected phase", "display_order": 1, "duration_weeks": 4},
    )
    assert blocked_write.status_code == 403

    csrf = auth_client.get("/api/v1/auth/csrf").json()["data"]["csrf_token"]
    rejected_origin = auth_client.post(
        "/api/v1/auth/logout",
        headers={"X-CSRF-Token": csrf, "Origin": "https://attacker.example"},
    )
    assert rejected_origin.status_code == 403

    logout = auth_client.post(
        "/api/v1/auth/logout",
        headers={
            "X-CSRF-Token": csrf,
            "Origin": settings.frontend_origins[0],
        },
    )
    assert logout.status_code == 204
    assert auth_client.get("/api/v1/auth/me").status_code == 401


def test_login_rate_limit_returns_retry_after(auth_client):
    for _ in range(login_rate_limiter.max_attempts):
        response = auth_client.post(
            "/api/v1/auth/login",
            json={"username": TEST_USERNAME, "password": "incorrect-password"},
        )
        assert response.status_code == 401

    limited = auth_client.post(
        "/api/v1/auth/login",
        json={"username": TEST_USERNAME, "password": "incorrect-password"},
    )

    assert limited.status_code == 429
    assert int(limited.headers["retry-after"]) > 0


def test_production_session_cookie_requires_secure_host_prefix():
    from app.core.config import Settings

    production = Settings(_env_file=None, app_env="production")

    assert production.session_cookie_secure is True
    assert production.session_cookie_name.startswith("__Host-")
