"""
Tests for URL validation rules.

Gherkin scenario covered:
  - "Reject syntactically invalid URL" (FR-08)

Requirement traceability: FR-08, NFR-04
Validation rules from specs/url-shortener.yaml:
  - MUST begin with http:// or https://
  - MUST conform to RFC 3986 syntax
  - MUST NOT exceed 2048 characters
  - MUST NOT resolve to loopback / link-local / private ranges (SSRF)
"""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


class TestSchemeValidation:
    """FR-08: URL must use http or https scheme"""

    async def test_invalid_url_no_scheme_returns_422(
        self, client: AsyncClient, invalid_url_no_scheme: str
    ):
        # FR-08 — Gherkin: "Reject syntactically invalid URL"
        response = await client.post("/urls", json={"url": invalid_url_no_scheme})
        assert response.status_code == 422

    async def test_invalid_url_no_scheme_error_code(
        self, client: AsyncClient, invalid_url_no_scheme: str
    ):
        # FR-08, FR-11
        response = await client.post("/urls", json={"url": invalid_url_no_scheme})
        assert response.json()["code"] == "invalid_url"

    async def test_invalid_url_no_scheme_error_has_message(
        self, client: AsyncClient, invalid_url_no_scheme: str
    ):
        # FR-11: structured error MUST include human-readable message
        response = await client.post("/urls", json={"url": invalid_url_no_scheme})
        assert "message" in response.json()
        assert len(response.json()["message"]) > 0

    async def test_ftp_scheme_rejected(
        self, client: AsyncClient, invalid_url_ftp_scheme: str
    ):
        # FR-08: only http/https allowed
        response = await client.post("/urls", json={"url": invalid_url_ftp_scheme})
        assert response.status_code == 422
        assert response.json()["code"] == "invalid_url"

    async def test_http_scheme_accepted(
        self, client: AsyncClient
    ):
        # FR-08: plain http is valid
        response = await client.post(
            "/urls", json={"url": "http://www.example.com/page"}
        )
        assert response.status_code == 201

    async def test_https_scheme_accepted(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-08: https is valid
        response = await client.post("/urls", json={"url": valid_url})
        assert response.status_code == 201


class TestURLLengthValidation:
    """Validation rule: URL MUST NOT exceed 2048 characters"""

    async def test_url_exceeding_2048_chars_returns_422(
        self, client: AsyncClient, invalid_url_too_long: str
    ):
        # FR-08
        response = await client.post("/urls", json={"url": invalid_url_too_long})
        assert response.status_code == 422

    async def test_url_at_2048_chars_boundary_rejected(self, client: AsyncClient):
        # FR-08 — edge case: exactly 2049 chars
        url = "https://www.example.com/" + "a" * (2049 - len("https://www.example.com/"))
        response = await client.post("/urls", json={"url": url})
        assert response.status_code == 422

    async def test_url_at_2048_chars_accepted(self, client: AsyncClient):
        # FR-08 — edge case: exactly 2048 chars should pass length check
        base = "https://www.example.com/"
        url = base + "a" * (2048 - len(base))
        response = await client.post("/urls", json={"url": url})
        # May be 201 or fail for other reasons; must NOT be length-rejected
        assert response.status_code != 422 or response.json()["code"] != "invalid_url"


class TestSSRFPrevention:
    """Validation rule: private/loopback/link-local hosts MUST be rejected (NFR-04)"""

    async def test_private_ip_url_rejected(
        self, client: AsyncClient, private_ip_url: str
    ):
        # FR-08, NFR-04: RFC 1918 range (192.168.x.x)
        response = await client.post("/urls", json={"url": private_ip_url})
        assert response.status_code == 422
        assert response.json()["code"] == "invalid_url"

    async def test_loopback_url_rejected(
        self, client: AsyncClient, loopback_url: str
    ):
        # FR-08, NFR-04: 127.0.0.1 loopback
        response = await client.post("/urls", json={"url": loopback_url})
        assert response.status_code == 422
        assert response.json()["code"] == "invalid_url"

    async def test_link_local_url_rejected(
        self, client: AsyncClient, link_local_url: str
    ):
        # FR-08, NFR-04: 169.254.x.x link-local (cloud metadata endpoint)
        response = await client.post("/urls", json={"url": link_local_url})
        assert response.status_code == 422
        assert response.json()["code"] == "invalid_url"

    async def test_empty_url_rejected(self, client: AsyncClient):
        # FR-08: empty string is not a valid URL
        response = await client.post("/urls", json={"url": ""})
        assert response.status_code == 422

    async def test_missing_url_field_rejected(self, client: AsyncClient):
        # FR-08, FR-11: url field is required
        response = await client.post("/urls", json={})
        assert response.status_code in (422, 400)
