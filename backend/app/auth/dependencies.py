import hmac
from dataclasses import dataclass, field
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.auth.security import csrf_token_for_session, session_token_hash
from app.core.config import settings
from app.database.session import get_db
from app.models.auth import AuthSession, AuthUser

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


@dataclass(slots=True)
class AuthenticatedSession:
    user: AuthUser
    session: AuthSession
    raw_token: str = field(repr=False)
    csrf_token: str = field(repr=False)


def require_authenticated_request(
    request: Request,
    database: Session = Depends(get_db),
) -> AuthenticatedSession:
    raw_token = request.cookies.get(settings.session_cookie_name)
    if not raw_token:
        raise HTTPException(status_code=401, detail="Authentication required.")

    now = datetime.now(timezone.utc)
    auth_session = database.scalar(
        select(AuthSession)
        .options(joinedload(AuthSession.user))
        .where(
            AuthSession.token_hash == session_token_hash(raw_token),
            AuthSession.expires_at > now,
        )
    )
    if auth_session is None or not auth_session.user.is_active:
        raise HTTPException(status_code=401, detail="Authentication required.")

    csrf_token = csrf_token_for_session(raw_token)
    if request.method.upper() not in SAFE_METHODS:
        origin = request.headers.get("origin")
        if origin is not None and origin not in settings.frontend_origins:
            raise HTTPException(status_code=403, detail="CSRF validation failed.")
        submitted_token = request.headers.get("x-csrf-token")
        if submitted_token is None or not hmac.compare_digest(
            submitted_token, csrf_token
        ):
            raise HTTPException(status_code=403, detail="CSRF validation failed.")

    return AuthenticatedSession(
        user=auth_session.user,
        session=auth_session,
        raw_token=raw_token,
        csrf_token=csrf_token,
    )
