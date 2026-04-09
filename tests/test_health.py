"""
Tests for the /health endpoint.

Requirement traceability: FR-11, NFR-07
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


class TestHealthEndpoint:

    # FR-11: RESTful API must return proper HTTP status codes
    async def test_health_returns_200(self, client: AsyncClient):
        """GET /health returns 200 OK."""
        # FR-11, NFR-07
        response = await client.get("/health")
        assert response.status_code == 200

    async def test_health_returns_json(self, client: AsyncClient):
        """GET /health response content-type is application/json."""
        # FR-11
        response = await client.get("/health")
        assert "application/json" in response.headers["content-type"]

    async def test_health_body_contains_status_ok(self, client: AsyncClient):
        """GET /health response body contains status: ok."""
        # NFR-07
        response = await client.get("/health")
        body = response.json()
        assert body["status"] == "ok"
