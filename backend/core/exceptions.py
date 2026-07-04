"""Custom exception classes and FastAPI exception handlers."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Base application error."""

    def __init__(self, detail: str, code: str, status_code: int = 500):
        self.detail = detail
        self.code = code
        self.status_code = status_code
        super().__init__(detail)


class NotConfiguredError(AppError):
    """Raised when a required external service is not configured."""

    def __init__(self, detail: str, code: str):
        super().__init__(detail=detail, code=code, status_code=503)


class CostLimitExceededError(AppError):
    """Raised when the monthly cost limit is exceeded."""

    def __init__(self) -> None:
        super().__init__(
            detail="Monthly cost limit exceeded",
            code="COST_LIMIT_EXCEEDED",
            status_code=402,
        )


class DocumentNotFoundError(AppError):
    """Raised when a document is not found."""

    def __init__(self, document_id: str) -> None:
        super().__init__(
            detail=f"Document {document_id} not found",
            code="DOCUMENT_NOT_FOUND",
            status_code=404,
        )


class QueryNotFoundError(AppError):
    """Raised when a query log is not found."""

    def __init__(self, query_id: str) -> None:
        super().__init__(
            detail=f"Query {query_id} not found",
            code="QUERY_NOT_FOUND",
            status_code=404,
        )


class InvalidFileError(AppError):
    """Raised when an uploaded file is invalid."""

    def __init__(self, detail: str) -> None:
        super().__init__(
            detail=detail,
            code="INVALID_FILE",
            status_code=422,
        )


class AuthError(AppError):
    """Raised for authentication/authorization failures."""

    def __init__(self, detail: str = "Authentication required", code: str = "AUTH_ERROR") -> None:
        super().__init__(detail=detail, code=code, status_code=401)


class ForbiddenError(AppError):
    """Raised when user lacks required permissions."""

    def __init__(self, detail: str = "Insufficient permissions") -> None:
        super().__init__(detail=detail, code="FORBIDDEN", status_code=403)


class RateLimitError(AppError):
    """Raised when rate limit is exceeded."""

    def __init__(self) -> None:
        super().__init__(
            detail="Rate limit exceeded. Please try again later.",
            code="RATE_LIMIT_EXCEEDED",
            status_code=429,
        )


def register_exception_handlers(app: FastAPI) -> None:
    """Register custom exception handlers on the FastAPI app."""

    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail, "code": exc.code},
        )
