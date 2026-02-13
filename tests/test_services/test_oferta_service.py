"""
Unit tests for OfertaService business logic.

Tests the service layer in isolation using mocked repository and RBAC.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.schemas.oferta import OfertaListResponse

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def mock_rbac_filters():
    """Sample RBAC filters for service initialization."""
    return {
        "username": "test.user",
        "role_name": "PROMOTOR",
        "hierarchy_level": 8,
        "data_scope": "personal_clients",
        "geographic_scope": "single_branch",
        "filter_type": "personal",
        "sucursal_id": 1,
        "distribuidor_id": 1,
    }


@pytest.fixture
def mock_db():
    """Mock async DB session."""
    session = AsyncMock()
    session.execute = AsyncMock()
    return session


# ============================================================================
# Tests: OfertaService.get_ofertas
# ============================================================================


@patch("app.services.oferta_service.RBACFilter")
@patch("app.services.oferta_service.OfertaRepository")
async def test_get_ofertas_returns_list(
    mock_repo_cls, mock_rbac_cls, mock_db, mock_rbac_filters
):
    """Service should return OfertaListResponse with transformed data."""
    from app.services.oferta_service import OfertaService

    # Setup mocks
    mock_repo = MagicMock()
    mock_repo.build_base_query = MagicMock(return_value=MagicMock())
    mock_repo.get_all = AsyncMock(return_value=[])
    mock_repo_cls.return_value = mock_repo

    mock_rbac = MagicMock()
    mock_rbac.apply_to_ofertas_query = AsyncMock(
        side_effect=lambda stmt: stmt
    )
    mock_rbac.get_filter_summary = MagicMock(
        return_value={
            "username": "test.user",
            "hierarchy_level": 8,
            "data_scope": "personal_clients",
            "geographic_scope": "single_branch",
            "filter_type": "personal",
        }
    )
    mock_rbac_cls.return_value = mock_rbac

    service = OfertaService(mock_db, mock_rbac_filters)
    result = await service.get_ofertas()

    assert isinstance(result, OfertaListResponse)
    assert result.status == "success"
    assert result.count == 0
    assert result.data == []


@patch("app.services.oferta_service.RBACFilter")
@patch("app.services.oferta_service.OfertaRepository")
async def test_get_ofertas_applies_etapa_filter(
    mock_repo_cls, mock_rbac_cls, mock_db, mock_rbac_filters
):
    """Service should call add_etapa_filter when etapa is provided."""
    from app.services.oferta_service import OfertaService

    mock_repo = MagicMock()
    mock_repo.build_base_query = MagicMock(return_value=MagicMock())
    mock_repo.add_etapa_filter = MagicMock(return_value=MagicMock())
    mock_repo.get_all = AsyncMock(return_value=[])
    mock_repo_cls.return_value = mock_repo

    mock_rbac = MagicMock()
    mock_rbac.apply_to_ofertas_query = AsyncMock(
        side_effect=lambda stmt: stmt
    )
    mock_rbac.get_filter_summary = MagicMock(
        return_value={
            "username": "test.user",
            "hierarchy_level": 8,
            "data_scope": "personal_clients",
            "geographic_scope": "single_branch",
            "filter_type": "personal",
        }
    )
    mock_rbac_cls.return_value = mock_rbac

    service = OfertaService(mock_db, mock_rbac_filters)
    await service.get_ofertas(etapa="Captura")

    mock_repo.add_etapa_filter.assert_called_once()


# ============================================================================
# Tests: OfertaService.get_oferta_by_id
# ============================================================================


@patch("app.services.oferta_service.RBACFilter")
@patch("app.services.oferta_service.OfertaRepository")
async def test_get_oferta_by_id_not_found(
    mock_repo_cls, mock_rbac_cls, mock_db, mock_rbac_filters
):
    """Service should return ErrorResponse when oferta not found."""
    from app.services.oferta_service import OfertaService

    mock_repo = MagicMock()
    mock_repo.build_base_query = MagicMock(return_value=MagicMock())
    mock_repo.add_id_filter = MagicMock(return_value=MagicMock())
    mock_repo.get_by_id = AsyncMock(return_value=None)
    mock_repo_cls.return_value = mock_repo

    mock_rbac = MagicMock()
    mock_rbac.apply_to_ofertas_query = AsyncMock(
        side_effect=lambda stmt: stmt
    )
    mock_rbac_cls.return_value = mock_rbac

    service = OfertaService(mock_db, mock_rbac_filters)
    result = await service.get_oferta_by_id(999)

    assert result.status == "error"
    assert "no encontrada" in result.message


# ============================================================================
# Tests: OfertaService.get_ofertas_stats_by_etapa
# ============================================================================


@patch("app.services.oferta_service.RBACFilter")
@patch("app.services.oferta_service.OfertaRepository")
async def test_get_stats_empty(
    mock_repo_cls, mock_rbac_cls, mock_db, mock_rbac_filters
):
    """Stats should return 0 total when no ofertas exist."""
    from app.services.oferta_service import OfertaService

    mock_repo = MagicMock()
    mock_repo.build_stats_query = MagicMock(return_value=MagicMock())
    mock_repo.get_stats_by_etapa = AsyncMock(return_value=[])
    mock_repo_cls.return_value = mock_repo

    mock_rbac = MagicMock()
    mock_rbac.apply_to_ofertas_query = AsyncMock(
        side_effect=lambda stmt: stmt
    )
    mock_rbac.get_filter_summary = MagicMock(
        return_value={
            "username": "test.user",
            "hierarchy_level": 8,
            "data_scope": "personal_clients",
            "geographic_scope": "single_branch",
            "filter_type": "personal",
        }
    )
    mock_rbac_cls.return_value = mock_rbac

    service = OfertaService(mock_db, mock_rbac_filters)
    result = await service.get_ofertas_stats_by_etapa()

    assert result.status == "success"
    assert result.total == 0
    assert result.stats == {}
