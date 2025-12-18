"""
Ofertas API endpoints with RBAC.

Row-Level Security (RLS) is applied to all endpoints via service layer.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.rbac import extract_rbac_filters
from app.services import OfertaService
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


@router.get("/ofertas")
async def get_ofertas(
    etapa: str | None = Query(None, description="Filter by etapa"),
    estatus: str | None = Query(None, description="Filter by estatus"),
    limit: int = Query(100, ge=1, le=1000, description="Max results"),
    service: OfertaService = Depends(get_oferta_service)
):
    """
    Get ofertas with RLS filtering.

    Access is automatically restricted based on user's role:
    - Level 1-2: All ofertas
    - Level 3-4: Regional ofertas
    - Level 5-6: Supervised branches
    - Level 7: Functional area
    - Level 8-9: Only own ofertas
    """
    return await service.get_ofertas(etapa=etapa, estatus=estatus, limit=limit)


@router.get("/ofertas/{id_oferta}")
async def get_oferta_detail(
    id_oferta: int,
    service: OfertaService = Depends(get_oferta_service)
):
    """
    Get detailed information about a specific oferta.

    RLS is applied - user can only see ofertas they have access to.
    """
    return await service.get_oferta_by_id(id_oferta)


@router.get("/ofertas/stats/by-etapa")
async def get_ofertas_stats_by_etapa(
    service: OfertaService = Depends(get_oferta_service)
):
    """
    Get statistics of ofertas grouped by etapa.

    RLS is applied - stats only include ofertas user has access to.
    """
    return await service.get_ofertas_stats_by_etapa()
