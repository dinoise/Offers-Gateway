"""
Tests for /api/v1/rbac endpoints.

Tests RBAC context retrieval and access validation.
"""

from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient

from app.api.v1.routes.rbac import get_rbac_service
from app.main import app
from app.schemas.rbac import (
    AccessValidation,
    AccessValidationResponse,
    RBACContext,
    RBACContextResponse,
)

# ============================================================================
# Sample response data
# ============================================================================

SAMPLE_CONTEXT = RBACContext(
    username="test.user",
    user_pk=1,
    role_id=4,
    role_name="PROMOTOR",
    hierarchy_level=8,
    hierarchy_level_source="role",
    hierarchy_level_role=8,
    hierarchy_level_geografico=None,
    data_scope="personal_clients",
    geographic_scope="single_branch",
    sucursal_id=1,
    distribuidor_id=1,
    estatus="1",
)

SAMPLE_CONTEXT_RESPONSE = RBACContextResponse(
    status="success",
    data=SAMPLE_CONTEXT,
)

SAMPLE_VALIDATION = AccessValidation(
    username="test.user",
    resource_type="ofertas",
    has_access=True,
    hierarchy_level=8,
    message="User has access to ofertas",
)

SAMPLE_VALIDATION_RESPONSE = AccessValidationResponse(
    status="success",
    data=SAMPLE_VALIDATION,
)

SAMPLE_VALIDATION_DENIED = AccessValidationResponse(
    status="success",
    data=AccessValidation(
        username="test.user",
        resource_type="financial_data",
        has_access=False,
        hierarchy_level=8,
        message="User does not have access to financial_data",
    ),
)


# ============================================================================
# Fixture: mock RBAC service via dependency override
# ============================================================================


@pytest.fixture
def mock_rbac_service():
    """Create a mock RBACService."""
    mock_service = AsyncMock()
    mock_service.get_user_context = AsyncMock(return_value=SAMPLE_CONTEXT_RESPONSE)
    mock_service.validate_user_access = AsyncMock(return_value=SAMPLE_VALIDATION_RESPONSE)
    return mock_service


@pytest.fixture
async def rbac_client(mock_rbac_service):
    """Client with mocked RBACService."""
    app.dependency_overrides[get_rbac_service] = lambda: mock_rbac_service

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# ============================================================================
# Tests: GET /api/v1/rbac/context/{username}
# ============================================================================


async def test_rbac_context_valid_user(rbac_client):
    """GET /rbac/context/test.user should return RBAC context."""
    response = await rbac_client.get("/api/v1/rbac/context/test.user")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["data"]["username"] == "test.user"
    assert data["data"]["role_name"] == "PROMOTOR"


async def test_rbac_context_user_not_found(rbac_client, mock_rbac_service):
    """GET /rbac/context/unknown should return 404."""
    mock_rbac_service.get_user_context = AsyncMock(
        side_effect=HTTPException(status_code=404, detail="User not found")
    )

    response = await rbac_client.get("/api/v1/rbac/context/unknown")
    assert response.status_code == 404


# ============================================================================
# Tests: GET /api/v1/rbac/validate/{username}
# ============================================================================


async def test_rbac_validate_access_granted(rbac_client):
    """GET /rbac/validate/test.user?resource_type=ofertas should validate access."""
    response = await rbac_client.get(
        "/api/v1/rbac/validate/test.user?resource_type=ofertas"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["data"]["has_access"] is True


async def test_rbac_validate_access_denied(rbac_client, mock_rbac_service):
    """Validation should return denied for restricted resources."""
    mock_rbac_service.validate_user_access = AsyncMock(
        return_value=SAMPLE_VALIDATION_DENIED
    )

    response = await rbac_client.get(
        "/api/v1/rbac/validate/test.user?resource_type=financial_data"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["has_access"] is False


async def test_rbac_validate_default_resource_type(rbac_client):
    """Validation without resource_type should default to 'ofertas'."""
    response = await rbac_client.get("/api/v1/rbac/validate/test.user")
    assert response.status_code == 200
