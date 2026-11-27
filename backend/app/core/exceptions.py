import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.schemas.common import ApiError, ErrorResponse, ValidationIssue

logger = logging.getLogger(__name__)


class ResourceConflict(Exception):
    def __init__(self, message: str = "The change conflicts with existing records."):
        self.message = message
        super().__init__(message)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ResourceConflict)
    async def handle_resource_conflict(
        _request: Request,
        exception: ResourceConflict,
    ) -> JSONResponse:
        body = ErrorResponse(
            error=ApiError(code="resource_conflict", message=exception.message)
        )
        return JSONResponse(status_code=409, content=body.model_dump(mode="json"))

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        _request: Request,
        exception: StarletteHTTPException,
    ) -> JSONResponse:
        message = (
            exception.detail
            if isinstance(exception.detail, str)
            else "The request could not be completed."
        )
        body = ErrorResponse(
            error=ApiError(code="http_error", message=message)
        )
        return JSONResponse(
            status_code=exception.status_code,
            content=body.model_dump(mode="json"),
            headers=exception.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_exception(
        _request: Request,
        exception: RequestValidationError,
    ) -> JSONResponse:
        issues = [
            ValidationIssue(
                location=[
                    part if isinstance(part, (str, int)) else str(part)
                    for part in error["loc"]
                ],
                message=error["msg"],
                type=error["type"],
            )
            for error in exception.errors()
        ]
        logger.info(
            "Request validation failed",
            extra={
                "event": "request.validation_failed",
                "error_count": len(issues),
            },
        )
        body = ErrorResponse(
            error=ApiError(
                code="validation_error",
                message="Request validation failed.",
                details=issues,
            )
        )
        return JSONResponse(status_code=422, content=body.model_dump(mode="json"))

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(
        _request: Request,
        exception: Exception,
    ) -> JSONResponse:
        logger.error(
            "Unhandled API exception",
            extra={
                "event": "request.unhandled_exception",
                "error_type": type(exception).__name__,
            },
        )
        body = ErrorResponse(
            error=ApiError(
                code="internal_server_error",
                message="An unexpected error occurred.",
            )
        )
        return JSONResponse(status_code=500, content=body.model_dump(mode="json"))
