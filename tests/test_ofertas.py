"""
Tests for /api/v1/ofertas endpoints.

All tests use mocked services via dependency_overrides.
"""

from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.v1.routes.ofertas import get_oferta_service
from app.main import app
from app.schemas.base import ErrorResponse, RBACFiltersInfo
from app.schemas.oferta import (
    OfertaDetail,
    OfertaDetailResponse,
    OfertaListResponse,
    OfertaStatsResponse,
    OfertaSummary,
    ReembolsoPendienteItem,
    ReembolsoPendienteResponse,
)

# ============================================================================
# Sample response data
# ============================================================================

SAMPLE_RBAC_INFO = RBACFiltersInfo(
    username="test.user",
    hierarchy_level=8,
    data_scope="personal_clients",
    geographic_scope="single_branch",
    filter_type="personal",
)

SAMPLE_OFERTA_LIST = OfertaListResponse(
    status="success",
    count=2,
    data=[
        OfertaSummary(
            id_oferta=1,
            etapa="Captura",
            cliente_nombre="Juan Perez",
            monto_financiar=40000.00,
        ),
        OfertaSummary(
            id_oferta=2,
            etapa="Autorización",
            cliente_nombre="Maria Lopez",
            monto_financiar=55000.00,
        ),
    ],
    filters_applied=SAMPLE_RBAC_INFO,
)

SAMPLE_OFERTA_DETAIL = OfertaDetailResponse(
    status="success",
    data=OfertaDetail(
        id_oferta=1,
        etapa="Captura",
        cliente_nombre="Juan Perez",
        monto_financiar=40000.00,
        numero_promotor="PROM-001",
        modelo_moto="Honda Wave 110",
        marca_moto="Honda",
    ),
)

SAMPLE_STATS = OfertaStatsResponse(
    status="success",
    stats={"Captura": 5, "Autorización": 3, "Entrega": 2},
    total=10,
    filters_applied=SAMPLE_RBAC_INFO,
)

SAMPLE_REEMBOLSOS = ReembolsoPendienteResponse(
    status="success",
    cantidad=2,
    total_deuda=95000.00,
    limit=10,
    offset=0,
    ofertas=[
        ReembolsoPendienteItem(
            id_oferta=10,
            cliente_nombre="Carlos Gomez",
            monto_financiar=45000.00,
        ),
        ReembolsoPendienteItem(
            id_oferta=11,
            cliente_nombre="Ana Martinez",
            monto_financiar=50000.00,
        ),
    ],
    filters_applied=SAMPLE_RBAC_INFO,
)


# ============================================================================
# Fixture: mock service via dependency override
# ============================================================================


@pytest.fixture
def mock_oferta_service():
    """Create a mock OfertaService and override the dependency."""
    mock_service = AsyncMock()
    mock_service.get_ofertas = AsyncMock(return_value=SAMPLE_OFERTA_LIST)
    mock_service.get_oferta_by_id = AsyncMock(return_value=SAMPLE_OFERTA_DETAIL)
    mock_service.get_ofertas_stats_by_etapa = AsyncMock(return_value=SAMPLE_STATS)
    mock_service.get_reembolsos_pendientes = AsyncMock(return_value=SAMPLE_REEMBOLSOS)
    return mock_service


@pytest.fixture
async def ofertas_client(mock_oferta_service):
    """Client with mocked OfertaService."""
    app.dependency_overrides[get_oferta_service] = lambda: mock_oferta_service

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# ============================================================================
# Tests: GET /api/v1/ofertas
# ============================================================================


async def test_get_ofertas_returns_200(ofertas_client):
    """GET /ofertas should return 200 with valid data."""
    response = await ofertas_client.get("/api/v1/ofertas")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["count"] == 2
    assert len(data["data"]) == 2


async def test_get_ofertas_with_etapa_filter(ofertas_client):
    """GET /ofertas?etapa=Captura should work."""
    response = await ofertas_client.get("/api/v1/ofertas?etapa=Captura")
    assert response.status_code == 200


async def test_get_ofertas_with_date_range(ofertas_client):
    """GET /ofertas with date range should work."""
    response = await ofertas_client.get(
        "/api/v1/ofertas?fecha_desde=2024-01-01&fecha_hasta=2024-12-31"
    )
    assert response.status_code == 200


async def test_get_ofertas_pagination(ofertas_client, mock_oferta_service):
    """GET /ofertas with limit/offset should work."""
    empty_response = OfertaListResponse(
        status="success",
        count=0,
        data=[],
        filters_applied=SAMPLE_RBAC_INFO,
    )
    mock_oferta_service.get_ofertas = AsyncMock(return_value=empty_response)

    response = await ofertas_client.get("/api/v1/ofertas?limit=10&offset=20")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 0


async def test_get_ofertas_invalid_date_format(ofertas_client):
    """GET /ofertas with invalid date should return 422."""
    response = await ofertas_client.get("/api/v1/ofertas?fecha_desde=invalid")
    assert response.status_code == 422


# ============================================================================
# Tests: GET /api/v1/ofertas/{id_oferta}
# ============================================================================


async def test_get_oferta_detail_by_id(ofertas_client):
    """GET /ofertas/1 should return oferta detail."""
    response = await ofertas_client.get("/api/v1/ofertas/1")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["data"]["id_oferta"] == 1


async def test_get_oferta_detail_not_found(ofertas_client, mock_oferta_service):
    """GET /ofertas/999 should return error when not found."""
    error_resp = ErrorResponse(
        status="error",
        message="Oferta no encontrada o no tienes permiso para verla",
    )
    mock_oferta_service.get_oferta_by_id = AsyncMock(return_value=error_resp)

    response = await ofertas_client.get("/api/v1/ofertas/999")
    assert response.status_code == 200  # Endpoint returns 200 with error body
    data = response.json()
    assert data["status"] == "error"


# ============================================================================
# Tests: GET /api/v1/ofertas/stats/by-etapa
# ============================================================================


async def test_get_ofertas_stats(ofertas_client):
    """GET /ofertas/stats/by-etapa should return stats."""
    response = await ofertas_client.get("/api/v1/ofertas/stats/by-etapa")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["total"] == 10
    assert "Captura" in data["stats"]


# ============================================================================
# Tests: GET /api/v1/ofertas/resumen/reembolsos-pendientes
# ============================================================================


async def test_get_reembolsos_pendientes(ofertas_client):
    """GET /ofertas/resumen/reembolsos-pendientes should return summary."""
    response = await ofertas_client.get("/api/v1/ofertas/resumen/reembolsos-pendientes")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["cantidad"] == 2
    assert data["total_deuda"] == 95000.00
    assert len(data["ofertas"]) == 2
