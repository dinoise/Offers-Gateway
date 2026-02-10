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
    ReembolsoPendienteResponse,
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
    summary="Get ofertas with RLS filtering - Universal route for AI agent",
    description="""
        Retrieve ofertas with Row-Level Security (single route, multiple capabilities).

        **RBAC Access Levels:**
        - Level 1-2 (Dirección): All ofertas
        - Level 3-4 (Regional/Divisional): Regional ofertas
        - Level 5-6 (Supervisión): Supervised branches
        - Level 7 (Análisis): Functional area
        - Level 8-9 (Operaciones): Only own ofertas

        **Query Capabilities:**
        - Basic filters: etapa, estatus
        - Search by sucursal: sucursal_nombre (requires level 1-4)
        - Search by client: cliente_nombre (all levels)
        - Search by distribuidor: distribuidor_nombre (requires level 1-4)
        - Date range: fecha_desde, fecha_hasta
        - Amount range: monto_min, monto_max
        - Pagination: limit, offset

        **Examples:**
        - Simple: ?etapa=seguimiento
        - By branch: ?sucursal_nombre=Vento Morelia
        - By client: ?cliente_nombre=Juan Pérez
        - By date: ?fecha_desde=2024-01-01&fecha_hasta=2024-12-31
        - By amount: ?monto_min=50000
        - Combined: ?etapa=autorizada&sucursal_nombre=Vento&monto_min=30000
    """,
    responses={
        200: {
            "description": "List of ofertas with applied filters",
            "model": OfertaListResponse,
        },
        403: {
            "description": "Access denied (insufficient permissions for requested filter)",
        },
        404: {
            "description": "Sucursal/Distribuidor not found",
        }
    }
)
async def get_ofertas(
    # Filtros básicos
    etapa: str | None = Query(None, description="Filter by etapa (workflow stage)"),
    estatus: str | None = Query(None, description="Filter by estatus (status)"),

    # Búsquedas por entidades (para agente de IA)
    sucursal_nombre: str | None = Query(
        None,
        description="Search by sucursal name (fuzzy match). Requires level 1-4."
    ),
    cliente_nombre: str | None = Query(
        None,
        description="Search by client name (fuzzy match). Available to all levels."
    ),
    distribuidor_nombre: str | None = Query(
        None,
        description="Search by distribuidor name. Requires level 1-4."
    ),

    # Filtros de fecha
    fecha_desde: str | None = Query(
        None,
        description="Start date filter (YYYY-MM-DD)",
        pattern=r"^\d{4}-\d{2}-\d{2}$"
    ),
    fecha_hasta: str | None = Query(
        None,
        description="End date filter (YYYY-MM-DD)",
        pattern=r"^\d{4}-\d{2}-\d{2}$"
    ),

    # Filtros de monto
    monto_min: float | None = Query(None, ge=0, description="Minimum amount to finance"),
    monto_max: float | None = Query(None, ge=0, description="Maximum amount to finance"),

    # Paginación
    limit: int = Query(50, ge=1, le=1000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),

    # Servicio con RBAC
    service: OfertaService = Depends(get_oferta_service)
) -> OfertaListResponse:
    """
    Get ofertas with dynamic filtering and RLS.

    Single route handles all AI agent queries with automatic RBAC enforcement.

    Returns a validated OfertaListResponse with:
    - status: "success"
    - count: Number of ofertas returned
    - data: List of ofertas (with RBAC filtering applied)
    - filters_applied: RBAC context information

    Raises:
    - HTTPException 403: If user lacks permission for requested filter
    - HTTPException 404: If sucursal/distribuidor not found
    """
    return await service.get_ofertas(
        etapa=etapa,
        estatus=estatus,
        sucursal_nombre=sucursal_nombre,
        cliente_nombre=cliente_nombre,
        distribuidor_nombre=distribuidor_nombre,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        monto_min=monto_min,
        monto_max=monto_max,
        limit=limit,
        offset=offset
    )


@router.get(
    "/ofertas/resumen/reembolsos-pendientes",
    response_model=ReembolsoPendienteResponse,
    summary="Get pending reimbursements summary with RLS filtering",
    description="""
        Retrieve ofertas in stage 'Pendiente de Reembolso' with individual
        amounts and aggregated total debt.

        Results are filtered based on the user's role and permissions (RBAC).

        **Returns:**
        - cantidad: Total number of ofertas pending reimbursement
        - total_deuda: Sum of monto_financiar across ALL pending ofertas
        - ofertas: Paginated list with detail of each pending oferta
        - limit/offset: Pagination info

        **Note:** cantidad and total_deuda always reflect ALL matching ofertas,
        regardless of pagination. Only the ofertas list is paginated.
    """,
    responses={
        200: {
            "description": "Pending reimbursements summary",
            "model": ReembolsoPendienteResponse,
        }
    }
)
async def get_reembolsos_pendientes(
    limit: int = Query(10, ge=1, le=100, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    service: OfertaService = Depends(get_oferta_service)
) -> ReembolsoPendienteResponse:
    """
    Get ofertas pending reimbursement with totals.

    Returns a validated ReembolsoPendienteResponse with:
    - status: "success"
    - cantidad: Total number of pending ofertas (all, not just this page)
    - total_deuda: Aggregated debt amount (all, not just this page)
    - ofertas: Paginated detail of each pending oferta
    - filters_applied: RBAC context information

    RLS is applied - only shows ofertas the user has access to.
    """
    return await service.get_reembolsos_pendientes(limit=limit, offset=offset)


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
