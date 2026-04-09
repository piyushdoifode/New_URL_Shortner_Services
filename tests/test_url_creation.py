"""
Tests for POST /urls — URL creation endpoint.

Gherkin scenarios covered:
  - "Successfully shorten a valid URL"                  (FR-01, FR-11)
  - "Reject duplicate URL when allow_duplicate is false" (FR-09)
  - "Allow duplicate URL when allow_duplicate is true"   (FR-09)
  - "Reject URL identified as malicious"                 (FR-10, NFR-05)

Requirement traceability: FR-01, FR-06, FR-08, FR-09, FR-10, FR-11, NFR-03
"""

import re
import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

SHORT_CODE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{6,32}$")


class TestURLCreationHappyPath:
    """Gherkin: 'Successfully shorten a valid URL' — FR-01, FR-11"""

    async def test_create_url_returns_201(self, client: AsyncClient, valid_url: str):
        # FR-01, FR-11
        response = await client.post("/urls", json={"url": valid_url})
        assert response.status_code == 201

    async def test_create_url_response_contains_short_code(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-01
        response = await client.post("/urls", json={"url": valid_url})
        body = response.json()
        assert "short_code" in body

    async def test_create_url_short_code_min_length(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-01: short code MUST be at least 6 alphanumeric characters
        response = await client.post("/urls", json={"url": valid_url})
        short_code = response.json()["short_code"]
        assert len(short_code) >= 6

    async def test_create_url_short_code_url_safe_chars(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-01: short code MUST consist solely of URL-safe characters
        response = await client.post("/urls", json={"url": valid_url})
        short_code = response.json()["short_code"]
        assert SHORT_CODE_PATTERN.match(short_code), (
            f"short_code '{short_code}' contains disallowed characters"
        )

    async def test_create_url_response_contains_short_url(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-01, FR-11
        response = await client.post("/urls", json={"url": valid_url})
        body = response.json()
        assert "short_url" in body
        assert body["short_url"].startswith("http")

    async def test_create_url_response_contains_original_url(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-11
        response = await client.post("/urls", json={"url": valid_url})
        body = response.json()
        assert body["original_url"] == valid_url

    async def test_create_url_response_contains_created_at(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-11
        response = await client.post("/urls", json={"url": valid_url})
        body = response.json()
        assert "created_at" in body

    async def test_create_url_content_type_json(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-11: all API responses MUST use application/json
        response = await client.post("/urls", json={"url": valid_url})
        assert "application/json" in response.headers["content-type"]


class TestURLCreationWithExpiry:
    """FR-06: optional expiration date-time support"""

    async def test_create_url_with_future_expiry_returns_201(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-06
        payload = {"url": valid_url, "expires_at": "2099-12-31T23:59:59Z"}
        response = await client.post("/urls", json=payload)
        assert response.status_code == 201

    async def test_create_url_with_future_expiry_returns_expires_at(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-06
        payload = {"url": valid_url, "expires_at": "2099-12-31T23:59:59Z"}
        response = await client.post("/urls", json=payload)
        body = response.json()
        assert body["expires_at"] is not None

    async def test_create_url_without_expiry_expires_at_null(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-06: expires_at is optional; NULL when not provided
        response = await client.post("/urls", json={"url": valid_url})
        body = response.json()
        assert body.get("expires_at") is None

    async def test_create_url_with_past_expiry_returns_422(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-06 validation rule: expires_at in the past MUST be rejected
        payload = {"url": valid_url, "expires_at": "2000-01-01T00:00:00Z"}
        response = await client.post("/urls", json=payload)
        assert response.status_code == 422
        assert response.json()["code"] == "invalid_expiry"


class TestDuplicateURLHandling:
    """
    Gherkin: 'Reject duplicate URL when allow_duplicate is false' — FR-09
    Gherkin: 'Allow duplicate URL when allow_duplicate is true'   — FR-09
    """

    async def test_duplicate_url_rejected_by_default(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-09: duplicate MUST return 409 when allow_duplicate absent
        await client.post("/urls", json={"url": valid_url})
        response = await client.post("/urls", json={"url": valid_url})
        assert response.status_code == 409

    async def test_duplicate_url_error_code(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-09, FR-11
        await client.post("/urls", json={"url": valid_url})
        response = await client.post("/urls", json={"url": valid_url})
        assert response.json()["code"] == "duplicate_url"

    async def test_duplicate_url_returns_existing_short_code(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-09: error body MUST contain existing_short_code
        first = await client.post("/urls", json={"url": valid_url})
        original_code = first.json()["short_code"]
        second = await client.post("/urls", json={"url": valid_url})
        assert second.json()["existing_short_code"] == original_code

    async def test_duplicate_url_rejected_when_allow_duplicate_false(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-09: explicit allow_duplicate=false also triggers 409
        await client.post("/urls", json={"url": valid_url})
        response = await client.post(
            "/urls", json={"url": valid_url, "allow_duplicate": False}
        )
        assert response.status_code == 409

    async def test_duplicate_url_allowed_when_flag_true(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-09: allow_duplicate=true MUST issue a NEW short code
        first = await client.post("/urls", json={"url": valid_url})
        second = await client.post(
            "/urls", json={"url": valid_url, "allow_duplicate": True}
        )
        assert second.status_code == 201
        assert second.json()["short_code"] != first.json()["short_code"]


class TestMaliciousURLRejection:
    """
    Gherkin: 'Reject URL identified as malicious' — FR-10, NFR-05
    """

    async def test_malicious_url_returns_422(
        self, client: AsyncClient, malicious_url: str
    ):
        # FR-10
        response = await client.post("/urls", json={"url": malicious_url})
        assert response.status_code == 422

    async def test_malicious_url_error_code_unsafe_url(
        self, client: AsyncClient, malicious_url: str
    ):
        # FR-10, FR-11
        response = await client.post("/urls", json={"url": malicious_url})
        assert response.json()["code"] == "unsafe_url"
