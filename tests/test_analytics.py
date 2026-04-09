"""
Tests for GET /urls/{code}/analytics — analytics endpoint.

Requirement traceability: FR-03, FR-04, FR-05, FR-12, FR-11
"""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


class TestAnalyticsHappyPath:
    """FR-12: analytics data retrieval"""

    async def test_analytics_returns_200(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-12
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        response = await client.get(f"/urls/{code}/analytics")
        assert response.status_code == 200

    async def test_analytics_contains_click_count(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-03, FR-12
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        response = await client.get(f"/urls/{code}/analytics")
        body = response.json()
        assert "click_count" in body
        assert isinstance(body["click_count"], int)

    async def test_analytics_initial_click_count_is_zero(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-03: click_count starts at 0 before any redirect
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        response = await client.get(f"/urls/{code}/analytics")
        assert response.json()["click_count"] == 0

    async def test_analytics_contains_last_accessed(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-04, FR-12
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        response = await client.get(f"/urls/{code}/analytics")
        body = response.json()
        assert "last_accessed" in body

    async def test_analytics_initial_last_accessed_is_null(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-04: last_accessed is NULL before first redirect
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        response = await client.get(f"/urls/{code}/analytics")
        assert response.json()["last_accessed"] is None

    async def test_analytics_contains_referrers_array(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-05, FR-12
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        response = await client.get(f"/urls/{code}/analytics")
        body = response.json()
        assert "referrers" in body
        assert isinstance(body["referrers"], list)

    async def test_analytics_contains_short_code(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-12
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        response = await client.get(f"/urls/{code}/analytics")
        assert response.json()["short_code"] == code

    async def test_analytics_contains_original_url(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-12
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        response = await client.get(f"/urls/{code}/analytics")
        assert response.json()["original_url"] == valid_url

    async def test_analytics_content_type_json(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-11
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        response = await client.get(f"/urls/{code}/analytics")
        assert "application/json" in response.headers["content-type"]


class TestAnalyticsErrorCases:

    async def test_analytics_unknown_code_returns_404(self, client: AsyncClient):
        # FR-12, FR-11
        response = await client.get("/urls/nonexistentcode123/analytics")
        assert response.status_code == 404

    async def test_analytics_unknown_code_error_structure(self, client: AsyncClient):
        # FR-11
        response = await client.get("/urls/nonexistentcode123/analytics")
        body = response.json()
        assert body["code"] == "not_found"
        assert "message" in body

    async def test_analytics_referrer_count_increments(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-05, FR-03: each referrer hit increments its count
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]

        referrer = "https://referrer.example.com/"
        await client.get(
            f"/{code}", headers={"Referer": referrer}, follow_redirects=False
        )
        await client.get(
            f"/{code}", headers={"Referer": referrer}, follow_redirects=False
        )

        analytics = await client.get(f"/urls/{code}/analytics")
        referrers = analytics.json()["referrers"]
        match = next((r for r in referrers if r["referrer"] == referrer), None)
        assert match is not None
        assert match["count"] == 2
