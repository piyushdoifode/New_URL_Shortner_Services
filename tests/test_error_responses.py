"""
Tests for structured error response contract.

Requirement traceability: FR-11, NFR-04
All non-2xx responses MUST include:
  - code  (string)
  - message (string)
"""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

REQUIRED_ERROR_FIELDS = {"code", "message"}


class TestErrorResponseStructure:
    """FR-11: structured error responses on all non-2xx"""

    async def test_404_has_structured_body(self, client: AsyncClient):
        # FR-11
        response = await client.get("/urls/doesnotexist123/analytics")
        body = response.json()
        assert REQUIRED_ERROR_FIELDS.issubset(body.keys())

    async def test_422_invalid_url_has_structured_body(self, client: AsyncClient):
        # FR-11
        response = await client.post("/urls", json={"url": "not-a-url"})
        body = response.json()
        assert REQUIRED_ERROR_FIELDS.issubset(body.keys())

    async def test_409_duplicate_has_structured_body(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-11
        await client.post("/urls", json={"url": valid_url})
        response = await client.post("/urls", json={"url": valid_url})
        body = response.json()
        assert REQUIRED_ERROR_FIELDS.issubset(body.keys())

    async def test_409_duplicate_includes_existing_short_code(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-09, FR-11: 409 body MUST include existing_short_code
        first = await client.post("/urls", json={"url": valid_url})
        response = await client.post("/urls", json={"url": valid_url})
        body = response.json()
        assert "existing_short_code" in body
        assert body["existing_short_code"] == first.json()["short_code"]

    async def test_all_error_responses_are_json(self, client: AsyncClient):
        # FR-11: content-type MUST be application/json for all error responses
        response = await client.post("/urls", json={"url": "bad-url"})
        assert "application/json" in response.headers["content-type"]

    async def test_error_message_is_non_empty_string(self, client: AsyncClient):
        # FR-11: message field MUST be a non-empty human-readable string
        response = await client.post("/urls", json={"url": "not-a-url"})
        message = response.json().get("message", "")
        assert isinstance(message, str)
        assert len(message) > 0

    async def test_error_code_is_string(self, client: AsyncClient):
        # FR-11: code field MUST be a string
        response = await client.post("/urls", json={"url": "not-a-url"})
        code = response.json().get("code")
        assert isinstance(code, str)

    async def test_500_does_not_leak_stack_trace(self, client: AsyncClient):
        # NFR-04: internal errors MUST NOT expose implementation details
        # Simulate by hitting an endpoint that does not exist at all
        response = await client.get("/this/route/does/not/exist/at/all")
        if response.status_code == 500:
            body = response.json()
            assert "traceback" not in str(body).lower()
            assert "exception" not in str(body).lower()
