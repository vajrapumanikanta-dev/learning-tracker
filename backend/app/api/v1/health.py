import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.common import ApiResponse, ErrorResponse
from app.schemas.health import DatabaseReadiness, HealthStatus

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get(
    "/health",
    response_model=ApiResponse[HealthStatus],
    summary="Check API liveness",
)
def health_check() -> ApiResponse[HealthStatus]:
    return ApiResponse(
        data=HealthStatus(status="ok"),
        message="Learning Tracker API is running.",
    )


@router.get(
    "/ready",
    response_model=ApiResponse[DatabaseReadiness],
    responses={503: {"model": ErrorResponse, "description": "Database unavailable"}},
    summary="Check database readiness",
)
def readiness_check(
    database: Session = Depends(get_db),
) -> ApiResponse[DatabaseReadiness]:
    try:
        database.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.warning(
            "Database readiness check failed",
            extra={
                "event": "database.readiness_failed",
                "error_type": type(exc).__name__,
            },
        )
        raise HTTPException(
            status_code=503,
            detail="Database is unavailable.",
        ) from exc

    return ApiResponse(
        data=DatabaseReadiness(status="ready"),
        message="Database connection is ready.",
    )
