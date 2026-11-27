from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from app.auth.dependencies import (
    AuthenticatedSession,
    require_authenticated_request,
)
from app.auth.security import login_rate_limiter
from app.auth.service import (
    SESSION_TTL,
    authenticate_user,
    create_session,
    revoke_session,
)
from app.core.config import settings
from app.database.session import get_db
from app.models.auth import AuthUser
from app.schemas.common import ApiResponse
from app.api.v1.auth_schemas import (
    AuthUserResponse,
    CsrfTokenResponse,
    LoginRequest,
)

router = APIRouter()


def _client_key(request: Request) -> str:
    return request.client.host if request.client is not None else "unknown"


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=int(SESSION_TTL.total_seconds()),
        path="/",
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite="lax",
    )
    response.headers["Cache-Control"] = "no-store"


def _delete_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite="lax",
    )
    response.headers["Cache-Control"] = "no-store"


@router.post("/login", response_model=ApiResponse[AuthUserResponse])
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    database: Session = Depends(get_db),
) -> ApiResponse[AuthUserResponse]:
    client_key = _client_key(request)
    retry_after = login_rate_limiter.consume(client_key)
    if retry_after:
        raise HTTPException(
            status_code=429,
            detail="Too many sign-in attempts. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )

    user = authenticate_user(database, payload.username, payload.password)
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password.",
        )

    login_rate_limiter.reset(client_key)
    _, token = create_session(database, user)
    _set_session_cookie(response, token)
    return ApiResponse(
        data=AuthUserResponse(username=user.username),
        message="Signed in.",
    )


@router.get(
    "/me",
    response_model=ApiResponse[AuthUserResponse],
)
def current_user(
    response: Response,
    authenticated: AuthenticatedSession = Depends(require_authenticated_request),
) -> ApiResponse[AuthUserResponse]:
    response.headers["Cache-Control"] = "no-store"
    return ApiResponse(data=AuthUserResponse(username=authenticated.user.username))


@router.get(
    "/csrf",
    response_model=ApiResponse[CsrfTokenResponse],
)
def csrf_token(
    response: Response,
    authenticated: AuthenticatedSession = Depends(require_authenticated_request),
) -> ApiResponse[CsrfTokenResponse]:
    response.headers["Cache-Control"] = "no-store"
    return ApiResponse(
        data=CsrfTokenResponse(csrf_token=authenticated.csrf_token)
    )


@router.post("/logout", status_code=204)
def logout(
    authenticated: AuthenticatedSession = Depends(require_authenticated_request),
    database: Session = Depends(get_db),
) -> Response:
    revoke_session(database, authenticated.session)
    response = Response(status_code=204)
    _delete_session_cookie(response)
    return response
