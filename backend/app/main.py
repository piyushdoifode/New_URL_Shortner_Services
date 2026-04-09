"""
URL Shortener Service — FastAPI application entry point.

Requirement traceability: FR-11, NFR-04, NFR-06, NFR-07
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.exception_handlers import (
    duplicate_url_handler,
    expired_url_handler,
    invalid_expiry_handler,
    invalid_url_handler,
    not_found_handler,
    rate_limit_handler,
    short_code_exhaustion_handler,
    unhandled_exception_handler,
    unsafe_url_handler,
)
from app.core.config import settings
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

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    # Disable the default 422 detail leakage for validation errors
    # by overriding with our own structured handler where needed.
)

# ── CORS (restrict in production via environment config) ──────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Domain exception handlers (FR-11) ─────────────────────────────────────────
app.add_exception_handler(NotFoundError, not_found_handler)          # type: ignore[arg-type]
app.add_exception_handler(DuplicateURLError, duplicate_url_handler)  # type: ignore[arg-type]
app.add_exception_handler(ExpiredURLError, expired_url_handler)      # type: ignore[arg-type]
app.add_exception_handler(InvalidURLError, invalid_url_handler)      # type: ignore[arg-type]
app.add_exception_handler(UnsafeURLError, unsafe_url_handler)        # type: ignore[arg-type]
app.add_exception_handler(InvalidExpiryError, invalid_expiry_handler)# type: ignore[arg-type]
app.add_exception_handler(RateLimitError, rate_limit_handler)        # type: ignore[arg-type]
app.add_exception_handler(ShortCodeExhaustionError, short_code_exhaustion_handler)  # type: ignore[arg-type]
app.add_exception_handler(Exception, unhandled_exception_handler)    # type: ignore[arg-type]

# ── Routers (mounted in later tasks) ──────────────────────────────────────────
# from app.api.routers.urls import router as urls_router
# from app.api.routers.redirect import router as redirect_router
# from app.api.routers.analytics import router as analytics_router
# app.include_router(urls_router)
# app.include_router(redirect_router)
# app.include_router(analytics_router)


# ── Health check (TASK-01 acceptance criterion) ───────────────────────────────
@app.get("/health", tags=["ops"])
async def health_check() -> dict:
    return {"status": "ok", "service": settings.PROJECT_NAME}
