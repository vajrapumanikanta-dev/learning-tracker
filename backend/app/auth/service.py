import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.auth.security import (
    _dummy_password_hash,
    hash_password,
    session_token_hash,
    verify_password,
)
from app.models.auth import AuthSession, AuthUser

SESSION_TTL = timedelta(hours=12)


def authenticate_user(
    database: Session,
    username: str,
    password: str,
) -> AuthUser | None:
    user = database.scalar(select(AuthUser).where(AuthUser.username == username))
    password_hash = user.password_hash if user is not None else _dummy_password_hash
    valid_password = verify_password(password, password_hash)
    if user is None or not user.is_active or not valid_password:
        return None
    return user


def create_session(
    database: Session,
    user: AuthUser,
) -> tuple[AuthSession, str]:
    now = datetime.now(timezone.utc)
    database.execute(delete(AuthSession).where(AuthSession.expires_at <= now))

    token = secrets.token_urlsafe(32)
    auth_session = AuthSession(
        user_id=user.id,
        token_hash=session_token_hash(token),
        expires_at=now + SESSION_TTL,
    )
    database.add(auth_session)
    database.commit()
    return auth_session, token


def revoke_session(database: Session, auth_session: AuthSession) -> None:
    database.delete(auth_session)
    database.commit()


def set_admin_password(
    database: Session,
    user: AuthUser,
    password: str,
) -> None:
    user.password_hash = hash_password(password)
    database.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
    database.commit()
