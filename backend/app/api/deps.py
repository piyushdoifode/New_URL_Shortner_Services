"""
FastAPI dependency helpers shared across routers.
"""

from collections.abc import AsyncGenerator

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import AsyncSessionLocal


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


def get_client_id(request: Request) -> str:
    """
    Extract a stable client identifier for rate limiting and audit logging.

    Prefers X-Forwarded-For (set by a reverse proxy / API gateway) and
    falls back to the direct connection's host address (NFR-03, NFR-06).
    """
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # Take the first (leftmost) address — the original client
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
