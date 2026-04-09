"""
Global exception handlers.

Maps every typed domain exception to its HTTP status code and
returns a structured ErrorResponse (FR-11).
"""

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.errors import (
    DuplicateURLError,
    ExpiredURLError,
    InvalidExpiryError,
    InvalidURLError,
    NotFoundError,
    RateLimitError,
    ShortCodeExhaustionError,
    UnsafeURLError,
)


def _error(code: str, message: str) -> dict:
    return {"code": code, "message": message}


async def not_found_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content=_error("not_found", str(exc)))


async def duplicate_url_handler(
    request: Request, exc: DuplicateURLError
) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={
            "code": "duplicate_url",
            "message": str(exc),
            "existing_short_code": exc.existing_short_code,
        },
    )


async def expired_url_handler(
    request: Request, exc: ExpiredURLError
) -> JSONResponse:
    return JSONResponse(
        status_code=410,
        content={
            "code": "url_expired",
            "message": str(exc),
            "expired_at": exc.expired_at,
        },
    )


async def invalid_url_handler(
    request: Request, exc: InvalidURLError
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=_error("invalid_url", str(exc)),
    )


async def unsafe_url_handler(
    request: Request, exc: UnsafeURLError
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=_error("unsafe_url", str(exc)),
    )


async def invalid_expiry_handler(
    request: Request, exc: InvalidExpiryError
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=_error("invalid_expiry", str(exc)),
    )


async def rate_limit_handler(
    request: Request, exc: RateLimitError
) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        headers={"Retry-After": str(exc.retry_after)},
        content=_error("rate_limit_exceeded", str(exc)),
    )


async def short_code_exhaustion_handler(
    request: Request, exc: ShortCodeExhaustionError
) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content=_error(
            "service_unavailable",
            "Unable to generate a unique short code. Please try again later.",
        ),
    )


async def unhandled_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    # Never leak stack traces to clients (NFR-04)
    return JSONResponse(
        status_code=500,
        content=_error("internal_error", "An unexpected error occurred."),
    )
