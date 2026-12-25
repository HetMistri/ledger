from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.exceptions.errors import ExceptionAgentError
from app.ingestion.errors import (
    FileTooLargeError,
    IngestionError,
    InvalidEdgarReferenceError,
    InvalidFileTypeError,
    InvalidStatementError,
    StatementConflictError,
    StorageIntegrityError,
    UnsafeFilenameError,
)

_INGESTION_CODES: dict[type[IngestionError], str] = {
    UnsafeFilenameError: "unsafe_filename",
    InvalidFileTypeError: "invalid_file_type",
    FileTooLargeError: "file_too_large",
    InvalidStatementError: "invalid_statement",
    InvalidEdgarReferenceError: "invalid_edgar_reference",
    StatementConflictError: "statement_conflict",
    StorageIntegrityError: "storage_integrity_error",
}

_HTTP_CODES: dict[int, str] = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "file_too_large",
    415: "unsupported_media_type",
    422: "validation_error",
    500: "internal_error",
    501: "not_implemented",
}


class ApiError(Exception):
    status_code = 400
    code = "bad_request"

    def __init__(
        self,
        message: str,
        *,
        details: list[str] | None = None,
        status_code: int | None = None,
        code: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or []
        if status_code is not None:
            self.status_code = status_code
        if code is not None:
            self.code = code


class ServiceUnavailableError(ApiError):
    status_code = 501
    code = "service_not_available"

    def __init__(self, service: str) -> None:
        super().__init__(f"{service} is not implemented yet")


def error_response(
    *, status_code: int, code: str, message: str, details: list[str] | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details or []}},
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def handle_api_error(_request: Request, exc: ApiError) -> JSONResponse:
        return error_response(
            status_code=exc.status_code, code=exc.code, message=exc.message, details=exc.details
        )

    @app.exception_handler(IngestionError)
    async def handle_ingestion_error(_request: Request, exc: IngestionError) -> JSONResponse:
        return error_response(
            status_code=exc.status_code,
            code=_INGESTION_CODES.get(type(exc), "ingestion_error"),
            message=exc.message,
        )

    @app.exception_handler(ExceptionAgentError)
    async def handle_exception_agent_error(
        _request: Request, exc: ExceptionAgentError
    ) -> JSONResponse:
        return error_response(status_code=exc.status_code, code=exc.code, message=exc.message)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [
            f"{'.'.join(str(part) for part in error['loc'])}: {error['type']}"
            for error in exc.errors()
        ]
        return error_response(
            status_code=422, code="validation_error", message="request validation failed", details=details
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(
        _request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        return error_response(
            status_code=exc.status_code,
            code=_HTTP_CODES.get(exc.status_code, "http_error"),
            message=str(exc.detail),
        )

    @app.exception_handler(NotImplementedError)
    async def handle_not_implemented(_request: Request, _exc: NotImplementedError) -> JSONResponse:
        return error_response(
            status_code=501, code="service_not_available", message="service is not implemented yet"
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, _exc: Exception) -> JSONResponse:
        return error_response(
            status_code=500, code="internal_error", message="internal server error"
        )
