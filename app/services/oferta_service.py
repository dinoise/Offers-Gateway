"""
Oferta Service - Business Logic Layer.

Handles business logic for Oferta operations including RBAC enforcement.
"""

from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories import OfertaRepository
from app.core.rbac import RBACFilter
from app.core.logging import get_logger
from app.models import Oferta
from app.schemas.oferta import (
    OfertaSummary,
    OfertaDetail,
    OfertaListResponse,
    OfertaDetailResponse,
    OfertaStatsResponse,
)
from app.schemas.base import RBACFiltersInfo, ErrorResponse

logger = get_logger(__name__)


class OfertaService:
    """Service for Oferta business logic."""

    def __init__(self, db: AsyncSession, rbac_filters: dict):
        """
        Initialize service with database session and RBAC context.

        Args:
            db: AsyncSession for database operations
            rbac_filters: RBAC filters from request header
        """
        self.db = db
        self.rbac_filters = rbac_filters
        self.rbac = RBACFilter(rbac_filters, db=db)  # Pass db session for dynamic lookup
        self.repository = OfertaRepository(db)

        self.username = rbac_filters.get('username', 'unknown')
        self.hierarchy_level = rbac_filters.get('hierarchy_level', 9)

    async def get_ofertas(
        self,
        etapa: Optional[str] = None,
        estatus: Optional[str] = None,
        limit: int = 50
    ) -> OfertaListResponse:
        """
        Get ofertas with business logic and RBAC filtering.

        Args:
            etapa: Filter by etapa (optional)
            estatus: Filter by estatus (optional)
            limit: Maximum number of results

        Returns:
            OfertaListResponse with validated data
        """
        logger.info(
            f"Getting ofertas: user={self.username}, level={self.hierarchy_level}, "
            f"etapa={etapa}, estatus={estatus}"
        )

        # Build base query
        stmt = self.repository.build_base_query()

        # Apply user filters
        if etapa:
            stmt = self.repository.add_etapa_filter(stmt, etapa)
        if estatus:
            stmt = self.repository.add_estatus_filter(stmt, estatus)
        else:
            stmt = self.repository.add_estatus_filter(stmt)  # Default estatus

        # Apply RBAC filters (Row-Level Security)
        stmt = await self.rbac.apply_to_ofertas_query(stmt)

        # Execute query via repository
        ofertas = await self.repository.get_all(stmt, limit=limit)

        logger.info(
            f"✅ Returned {len(ofertas)} ofertas for {self.username} "
            f"(level {self.hierarchy_level}, filter: {self.rbac.get_filter_summary()['filter_type']})"
        )

        # Transform to Pydantic models
        ofertas_data = [OfertaSummary.model_validate(oferta) for oferta in ofertas]

        # Build RBAC filters info
        rbac_info = RBACFiltersInfo(**self.rbac.get_filter_summary())

        return OfertaListResponse(
            status="success",
            count=len(ofertas_data),
            data=ofertas_data,
            filters_applied=rbac_info
        )

    async def get_oferta_by_id(self, id_oferta: int) -> OfertaDetailResponse | ErrorResponse:
        """
        Get detailed information about a specific oferta with RBAC.

        Args:
            id_oferta: Oferta ID

        Returns:
            OfertaDetailResponse with validated data or ErrorResponse
        """
        logger.info(f"Getting oferta {id_oferta}: user={self.username}, level={self.hierarchy_level}")

        # Build query
        stmt = self.repository.build_base_query()
        stmt = self.repository.add_id_filter(stmt, id_oferta)

        # Apply RBAC filters
        stmt = await self.rbac.apply_to_ofertas_query(stmt)

        # Execute query via repository
        oferta = await self.repository.get_by_id(stmt)

        if not oferta:
            logger.warning(f"❌ Oferta {id_oferta} not found or access denied for {self.username}")
            return ErrorResponse(
                status="error",
                message="Oferta no encontrada o no tienes permiso para verla"
            )

        logger.info(f"✅ Oferta {id_oferta} returned for {self.username}")

        # Transform to Pydantic model
        oferta_data = OfertaDetail.model_validate(oferta)

        return OfertaDetailResponse(
            status="success",
            data=oferta_data
        )

    async def get_ofertas_stats_by_etapa(self) -> OfertaStatsResponse:
        """
        Get statistics of ofertas grouped by etapa with RBAC.

        Returns:
            OfertaStatsResponse with validated data
        """
        logger.info(f"Getting ofertas stats: user={self.username}, level={self.hierarchy_level}")

        # Build stats query
        stmt = self.repository.build_stats_query()

        # Apply RBAC filters
        stmt = await self.rbac.apply_to_ofertas_query(stmt)

        # Execute query via repository
        stats = await self.repository.get_stats_by_etapa(stmt)

        # Transform results
        stats_dict = {row.etapa or 'Sin etapa': row.count for row in stats}
        total = sum(stats_dict.values())

        logger.info(f"✅ Stats returned for {self.username}: {total} ofertas across {len(stats_dict)} etapas")

        # Build RBAC filters info
        rbac_info = RBACFiltersInfo(**self.rbac.get_filter_summary())

        return OfertaStatsResponse(
            status="success",
            stats=stats_dict,
            total=total,
            filters_applied=rbac_info
        )

