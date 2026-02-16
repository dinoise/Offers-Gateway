"""
Tests for health check and root endpoints.

These endpoints don't require DB or RBAC, so they test basic app functionality.
"""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
async def simple_client():
    """Client without any dependency overrides (health doesn't need them)."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac


async def test_health_endpoint_returns_200(simple_client):
    """Health check should always return 200."""
    response = await simple_client.get("/health")
    assert response.status_code == 200


async def test_health_response_structure(simple_client):
    """Health response must contain required fields."""
    response = await simple_client.get("/health")
    data = response.json()
    assert data["status"] == "healthy"
    assert "app" in data
    assert "version" in data
    assert "environment" in data
    assert "timestamp" in data


async def test_root_endpoint(simple_client):
    """Root endpoint should return welcome message."""
    response = await simple_client.get("/")
    assert response.status_code == 200


async def test_root_response_has_docs_url(simple_client):
    """Root response should include docs URL."""
    response = await simple_client.get("/")
    data = response.json()
    assert "message" in data
    assert "version" in data
    assert "docs" in data


async def test_openapi_schema_accessible(simple_client):
    """OpenAPI schema should be accessible at /openapi.json."""
    response = await simple_client.get("/openapi.json")
    assert response.status_code == 200
    data = response.json()
    assert "openapi" in data
    assert "paths" in data
