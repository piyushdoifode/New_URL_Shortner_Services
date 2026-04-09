"""
Tests for GET /{code} — redirect endpoint.

Gherkin scenario covered:
  - "Redirect to original URL via valid short code" (FR-02, FR-03, FR-04, FR-05)

Requirement traceability: FR-02, FR-03, FR-04, FR-05, FR-07, FR-11
"""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


class TestRedirectHappyPath:
    """Gherkin: 'Redirect to original URL via valid short code' — FR-02, FR-03, FR-04"""

    async def test_redirect_returns_3xx(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-02: MUST return 301 or 302
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        response = await client.get(f"/{code}", follow_redirects=False)
        assert response.status_code in (301, 302)

    async def test_redirect_location_header_is_original_url(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-02: Location header MUST equal the original URL
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        response = await client.get(f"/{code}", follow_redirects=False)
        assert response.headers["location"] == valid_url

    async def test_redirect_increments_click_count(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-03: click_count MUST increment by exactly 1 per redirect
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]

        # Get baseline
        analytics_before = await client.get(f"/urls/{code}/analytics")
        count_before = analytics_before.json()["click_count"]

        # Perform redirect
        await client.get(f"/{code}", follow_redirects=False)

        # Check count
        analytics_after = await client.get(f"/urls/{code}/analytics")
        count_after = analytics_after.json()["click_count"]

        assert count_after == count_before + 1

    async def test_redirect_updates_last_accessed(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-04: last_accessed MUST be updated to current UTC time
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]

        analytics_before = await client.get(f"/urls/{code}/analytics")
        last_accessed_before = analytics_before.json()["last_accessed"]

        await client.get(f"/{code}", follow_redirects=False)

        analytics_after = await client.get(f"/urls/{code}/analytics")
        last_accessed_after = analytics_after.json()["last_accessed"]

        # After first redirect, last_accessed MUST be set
        assert last_accessed_after is not None
        # If it was already set, the value must be updated
        if last_accessed_before is not None:
            assert last_accessed_after >= last_accessed_before

    async def test_redirect_captures_referrer_header(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-05: Referer header SHOULD be captured when present
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]

        referrer_value = "https://referring-site.example.com/"
        await client.get(
            f"/{code}",
            headers={"Referer": referrer_value},
            follow_redirects=False,
        )

        analytics = await client.get(f"/urls/{code}/analytics")
        referrers = analytics.json()["referrers"]
        referrer_urls = [r["referrer"] for r in referrers]
        assert referrer_value in referrer_urls

    async def test_redirect_multiple_times_increments_count_correctly(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-03: each redirect MUST increment by exactly 1
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]

        for _ in range(3):
            await client.get(f"/{code}", follow_redirects=False)

        analytics = await client.get(f"/urls/{code}/analytics")
        assert analytics.json()["click_count"] == 3


class TestRedirectErrorCases:

    async def test_unknown_code_returns_404(self, client: AsyncClient):
        # FR-11: unknown short code MUST return 404
        response = await client.get("/nonexistentcode123", follow_redirects=False)
        assert response.status_code == 404

    async def test_unknown_code_error_body_structure(self, client: AsyncClient):
        # FR-11: error response MUST be structured JSON
        response = await client.get("/nonexistentcode123", follow_redirects=False)
        body = response.json()
        assert "code" in body
        assert "message" in body
        assert body["code"] == "not_found"

    async def test_deleted_code_returns_404(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-13: deleted short code MUST return 404 on redirect
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        await client.delete(f"/urls/{code}")
        response = await client.get(f"/{code}", follow_redirects=False)
        assert response.status_code == 404
