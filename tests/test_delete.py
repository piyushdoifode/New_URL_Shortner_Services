"""
Tests for DELETE /urls/{code} — deletion endpoint.

Requirement traceability: FR-13, FR-11
"""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


class TestDeleteHappyPath:
    """FR-13: short URL deletion"""

    async def test_delete_returns_204(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-13
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        response = await client.delete(f"/urls/{code}")
        assert response.status_code == 204

    async def test_delete_response_has_no_body(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-13, FR-11: 204 MUST have no content body
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        response = await client.delete(f"/urls/{code}")
        assert response.content == b""

    async def test_deleted_code_redirect_returns_404(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-13: after deletion GET /{code} MUST return 404
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        await client.delete(f"/urls/{code}")
        response = await client.get(f"/{code}", follow_redirects=False)
        assert response.status_code == 404

    async def test_deleted_code_analytics_returns_404(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-13: after deletion analytics endpoint MUST also return 404
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        await client.delete(f"/urls/{code}")
        response = await client.get(f"/urls/{code}/analytics")
        assert response.status_code == 404


class TestDeleteErrorCases:

    async def test_delete_unknown_code_returns_404(self, client: AsyncClient):
        # FR-13, FR-11
        response = await client.delete("/urls/nonexistentcode123")
        assert response.status_code == 404

    async def test_delete_unknown_code_error_structure(self, client: AsyncClient):
        # FR-11
        response = await client.delete("/urls/nonexistentcode123")
        body = response.json()
        assert body["code"] == "not_found"
        assert "message" in body

    async def test_double_delete_returns_404(
        self, client: AsyncClient, valid_url: str
    ):
        # FR-13: second DELETE on same code MUST return 404
        create_resp = await client.post("/urls", json={"url": valid_url})
        code = create_resp.json()["short_code"]
        await client.delete(f"/urls/{code}")
        response = await client.delete(f"/urls/{code}")
        assert response.status_code == 404
