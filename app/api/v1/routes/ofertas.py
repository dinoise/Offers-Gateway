"""
Ofertas API endpoints with RBAC.

Row-Level Security (RLS) is applied to all endpoints via service layer.
All requests and responses are validated with Pydantic schemas.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.rbac import extract_rbac_filters
from app.services import OfertaService
from app.schemas.oferta import (
    OfertaListResponse,
    OfertaDetailResponse,
    OfertaStatsResponse,
)
from app.schemas.base import ErrorResponse
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


def get_oferta_service(
    rbac_filters: dict = Depends(extract_rbac_filters),
    db: AsyncSession = Depends(get_db)
) -> OfertaService:
    """
    Dependency to create OfertaService instance.

    Args:
        rbac_filters: RBAC filters from header
        db: Database session

    Returns:
        OfertaService instance
    """
    return OfertaService(db, rbac_filters)


@router.get(
    "/ofertas",
    response_model=OfertaListResponse,
    summary="Get ofertas with RLS filtering",
    description="""
        Retrieve a list of ofertas with Row-Level Security applied.

        Access is automatically restricted based on user's role:
        - Level 1-2 (Dirección): All ofertas
        - Level 3-4 (Regional/Divisional): Regional ofertas
        - Level 5-6 (Supervisión): Supervised branches
        - Level 7 (Análisis): Functional area
        - Level 8-9 (Operaciones): Only own ofertas
    """,
    responses={
        200: {
            "description": "List of ofertas with applied filters",
            "model": OfertaListResponse,
        }
    }
)
async def get_ofertas(
    etapa: str | None = Query(None, description="Filter by etapa (workflow stage)"),
    estatus: str | None = Query(None, description="Filter by estatus (status)"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    service: OfertaService = Depends(get_oferta_service)
) -> OfertaListResponse:
    """
    Get ofertas with RLS filtering.

    Returns a validated OfertaListResponse with:
    - status: "success"
    - count: Number of ofertas returned
    - data: List of ofertas (with RBAC filtering)
    - filters_applied: RBAC context information
    """
    return await service.get_ofertas(etapa=etapa, estatus=estatus, limit=limit)


@router.get(
    "/ofertas/{id_oferta}",
    response_model=OfertaDetailResponse | ErrorResponse,
    summary="Get oferta detail with RLS filtering",
    description="""
        Retrieve detailed information about a specific oferta.

        Access is restricted based on the user's role and permissions.
        Returns 404-like error if oferta doesn't exist or user doesn't have access.
    """,
    responses={
        200: {
            "description": "Detailed oferta information",
            "model": OfertaDetailResponse,
        },
        404: {
            "description": "Oferta not found or access denied",
            "model": ErrorResponse,
        }
    }
)
async def get_oferta_detail(
    id_oferta: int,
    service: OfertaService = Depends(get_oferta_service)
) -> OfertaDetailResponse | ErrorResponse:
    """
    Get detailed information about a specific oferta.

    Returns a validated OfertaDetailResponse with:
    - status: "success"
    - data: Detailed oferta information

    Or ErrorResponse if not found/no access:
    - status: "error"
    - message: Error description
    """
    return await service.get_oferta_by_id(id_oferta)


@router.get(
    "/ofertas/stats/by-etapa",
    response_model=OfertaStatsResponse,
    summary="Get statistics of ofertas grouped by etapa with RLS filtering",
    description="""
        Retrieve statistics of ofertas grouped by etapa (workflow stage).

        Results are filtered based on the user's role and permissions.
        Only counts ofertas the user has access to based on RBAC rules.
    """,
    responses={
        200: {
            "description": "Statistics grouped by etapa",
            "model": OfertaStatsResponse,
        }
    }
)
async def get_ofertas_stats_by_etapa(
    service: OfertaService = Depends(get_oferta_service)
) -> OfertaStatsResponse:
    """
    Get statistics of ofertas grouped by etapa.

    Returns a validated OfertaStatsResponse with:
    - status: "success"
    - stats: Dictionary mapping etapa to count
    - total: Total number of ofertas across all etapas
    - filters_applied: RBAC context information

    RLS is applied - stats only include ofertas user has access to.
    """
    return await service.get_ofertas_stats_by_etapa()
