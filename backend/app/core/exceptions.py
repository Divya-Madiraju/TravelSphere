from typing import Any, Optional
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class TravelSphereError(Exception):
    """Base domain exception mapped to structured HTTP responses."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        code: str = "BAD_REQUEST",
        details: Optional[Any] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details


class NotFoundError(TravelSphereError):
    def __init__(self, resource: str, identifier: Any = "") -> None:
        msg = f"{resource} not found" if not identifier else f"{resource} '{identifier}' not found"
        super().__init__(msg, status_code=status.HTTP_404_NOT_FOUND, code="NOT_FOUND")


class ConflictError(TravelSphereError):
    def __init__(self, message: str, details: Optional[Any] = None) -> None:
        super().__init__(message, status_code=status.HTTP_409_CONFLICT, code="CONFLICT", details=details)


class ForbiddenError(TravelSphereError):
    def __init__(self, message: str = "Access denied") -> None:
        super().__init__(message, status_code=status.HTTP_403_FORBIDDEN, code="FORBIDDEN")


class UnauthorizedError(TravelSphereError):
    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(message, status_code=status.HTTP_401_UNAUTHORIZED, code="UNAUTHORIZED")


class ValidationDomainError(TravelSphereError):
    def __init__(self, message: str, details: Optional[Any] = None) -> None:
        super().__init__(
            message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            code="VALIDATION_ERROR",
            details=details,
        )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(TravelSphereError)
    async def handle_domain_error(_request: Request, exc: TravelSphereError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": {
                    "code": "REQUEST_VALIDATION_ERROR",
                    "message": "Invalid request payload or query parameters",
                    "details": exc.errors(),
                }
            },
        )
