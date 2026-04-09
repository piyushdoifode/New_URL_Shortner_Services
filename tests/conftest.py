"""
Shared pytest fixtures for the URL Shortener test suite.

All fixtures use async patterns consistent with FastAPI + SQLAlchemy async.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.core.config import settings


# ── HTTP client fixture ───────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def client() -> AsyncClient:
    """Async HTTP test client wired to the FastAPI ASGI app."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as ac:
        yield ac


# ── Reusable test data ────────────────────────────────────────────────────────

@pytest.fixture
def valid_url() -> str:
    return "https://www.example.com/some/very/long/path?query=value"


@pytest.fixture
def another_valid_url() -> str:
    return "https://www.another-example.com/page"


@pytest.fixture
def invalid_url_no_scheme() -> str:
    return "not-a-valid-url"


@pytest.fixture
def invalid_url_ftp_scheme() -> str:
    return "ftp://files.example.com/resource"


@pytest.fixture
def invalid_url_too_long() -> str:
    return "https://www.example.com/" + "a" * 2048


@pytest.fixture
def private_ip_url() -> str:
    return "http://192.168.1.1/admin"


@pytest.fixture
def loopback_url() -> str:
    return "http://127.0.0.1/internal"


@pytest.fixture
def link_local_url() -> str:
    return "http://169.254.169.254/metadata"


@pytest.fixture
def malicious_url() -> str:
    # Known-bad URL used to trigger the safety checker stub
    return "https://malware.example.com/payload"


@pytest.fixture
def create_url_payload(valid_url) -> dict:
    return {"url": valid_url}


@pytest.fixture
def create_url_payload_with_expiry(valid_url) -> dict:
    return {
        "url": valid_url,
        "expires_at": "2099-12-31T23:59:59Z",
    }


@pytest.fixture
def past_expiry_payload(valid_url) -> dict:
    return {
        "url": valid_url,
        "expires_at": "2000-01-01T00:00:00Z",
    }
