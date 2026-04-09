"""
Tests for per-client rate limiting.

Requirement traceability: NFR-03, NFR-06
Rate limits (from specs/url-shortener.yaml NFR-03):
  - POST /urls  : 100 requests per minute per client
  - GET /{code} : 1000 requests per minute per client
"""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


class TestCreationRateLimit:
    """NFR-03: POST /urls rate limit — 100 req/min"""

    async def test_101st_create_request_returns_429(
        self, client: AsyncClient, valid_url: str
    ):
        # NFR-03: 101st request within the minute window MUST return 429
        # Uses allow_duplicate=true so each request is processed
        for i in range(100):
            await client.post(
                "/urls",
                json={"url": f"https://example.com/page{i}", "allow_duplicate": True},
                headers={"X-Forwarded-For": "10.0.0.1"},
            )

        response = await client.post(
            "/urls",
            json={"url": "https://example.com/page101", "allow_duplicate": True},
            headers={"X-Forwarded-For": "10.0.0.1"},
        )
        assert response.status_code == 429

    async def test_rate_limit_response_error_code(
        self, client: AsyncClient, valid_url: str
    ):
        # NFR-03, FR-11
        for i in range(100):
            await client.post(
                "/urls",
                json={"url": f"https://example.com/rl{i}", "allow_duplicate": True},
                headers={"X-Forwarded-For": "10.0.0.2"},
            )
        response = await client.post(
            "/urls",
            json={"url": "https://example.com/rl101", "allow_duplicate": True},
            headers={"X-Forwarded-For": "10.0.0.2"},
        )
        assert response.json()["code"] == "rate_limit_exceeded"

    async def test_rate_limit_response_has_retry_after_header(
        self, client: AsyncClient, valid_url: str
    ):
        # NFR-03: 429 response MUST include Retry-After header
        for i in range(100):
            await client.post(
                "/urls",
                json={"url": f"https://example.com/ra{i}", "allow_duplicate": True},
                headers={"X-Forwarded-For": "10.0.0.3"},
            )
        response = await client.post(
            "/urls",
            json={"url": "https://example.com/ra101", "allow_duplicate": True},
            headers={"X-Forwarded-For": "10.0.0.3"},
        )
        assert "retry-after" in response.headers
        assert int(response.headers["retry-after"]) > 0

    async def test_different_clients_have_independent_limits(
        self, client: AsyncClient, valid_url: str
    ):
        # NFR-03: rate limits are per-client, not global
        # Client A exhausts its limit
        for i in range(100):
            await client.post(
                "/urls",
                json={"url": f"https://example.com/ca{i}", "allow_duplicate": True},
                headers={"X-Forwarded-For": "10.1.0.1"},
            )
        await client.post(
            "/urls",
            json={"url": "https://example.com/ca101", "allow_duplicate": True},
            headers={"X-Forwarded-For": "10.1.0.1"},
        )

        # Client B should still be within limit
        response = await client.post(
            "/urls",
            json={"url": "https://example.com/cb1"},
            headers={"X-Forwarded-For": "10.1.0.2"},
        )
        assert response.status_code == 201
