"""
Oferta Service - Business Logic Layer.

Handles business logic for Oferta operations including RBAC enforcement.
"""

from typing import Dict, Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories import OfertaRepository
from app.core.rbac import RBACFilter
from app.core.logging import get_logger
from app.models import Oferta

logger = get_logger(__name__)


class OfertaService:
    """Service for Oferta business logic."""

    def __init__(self, db: AsyncSession, rbac_filters: Dict[str, Any]):
        """
        Initialize service with database session and RBAC context.

        Args:
            db: AsyncSession for database operations
            rbac_filters: RBAC filters from request header
        """
        self.db = db
        self.rbac_filters = rbac_filters
        self.rbac = RBACFilter(rbac_filters)
        self.repository = OfertaRepository(db)

        self.username = rbac_filters.get('username', 'unknown')
        self.hierarchy_level = rbac_filters.get('hierarchy_level', 9)

    async def get_ofertas(
        self,
        etapa: Optional[str] = None,
        estatus: Optional[str] = None,
        limit: int = 100
    ) -> Dict[str, Any]:
        """
        Get ofertas with business logic and RBAC filtering.

        Args:
            etapa: Filter by etapa (optional)
            estatus: Filter by estatus (optional)
            limit: Maximum number of results

        Returns:
            Dict with status, count, data, and filters_applied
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

        # Apply RBAC filters (Row-Level Security)
        stmt = self.rbac.apply_to_ofertas_query(stmt)

        # Execute query via repository
        ofertas = await self.repository.get_all(stmt, limit=limit)

        logger.info(
            f"✅ Returned {len(ofertas)} ofertas for {self.username} "
            f"(level {self.hierarchy_level}, filter: {self.rbac.get_filter_summary()['filter_type']})"
        )

        # Transform to response format
        ofertas_data = self._transform_ofertas_to_dict(ofertas)

        return {
            "status": "success",
            "count": len(ofertas_data),
            "data": ofertas_data,
            "filters_applied": self.rbac.get_filter_summary()
        }

    async def get_oferta_by_id(self, id_oferta: int) -> Dict[str, Any]:
        """
        Get detailed information about a specific oferta with RBAC.

        Args:
            id_oferta: Oferta ID

        Returns:
            Dict with status and data or error message
        """
        logger.info(f"Getting oferta {id_oferta}: user={self.username}, level={self.hierarchy_level}")

        # Build query
        stmt = self.repository.build_base_query()
        stmt = self.repository.add_id_filter(stmt, id_oferta)

        # Apply RBAC filters
        stmt = self.rbac.apply_to_ofertas_query(stmt)

        # Execute query via repository
        oferta = await self.repository.get_by_id(stmt)

        if not oferta:
            logger.warning(f"❌ Oferta {id_oferta} not found or access denied for {self.username}")
            return {
                "status": "error",
                "message": "Oferta no encontrada o no tienes permiso para verla"
            }

        logger.info(f"✅ Oferta {id_oferta} returned for {self.username}")

        # Transform to detailed response format
        oferta_data = self._transform_oferta_detail_to_dict(oferta)

        return {
            "status": "success",
            "data": oferta_data
        }

    async def get_ofertas_stats_by_etapa(self) -> Dict[str, Any]:
        """
        Get statistics of ofertas grouped by etapa with RBAC.

        Returns:
            Dict with status, stats, total, and filters_applied
        """
        logger.info(f"Getting ofertas stats: user={self.username}, level={self.hierarchy_level}")

        # Build stats query
        stmt = self.repository.build_stats_query()

        # Apply RBAC filters
        stmt = self.rbac.apply_to_ofertas_query(stmt)

        # Execute query via repository
        stats = await self.repository.get_stats_by_etapa(stmt)

        # Transform results
        stats_dict = {row.etapa or 'Sin etapa': row.count for row in stats}
        total = sum(stats_dict.values())

        logger.info(f"✅ Stats returned for {self.username}: {total} ofertas across {len(stats_dict)} etapas")

        return {
            "status": "success",
            "stats": stats_dict,
            "total": total,
            "filters_applied": self.rbac.get_filter_summary()
        }

    def _transform_ofertas_to_dict(self, ofertas: List[Oferta]) -> List[Dict[str, Any]]:
        """
        Transform Oferta instances to dictionary format for API response.

        Args:
            ofertas: List of Oferta instances

        Returns:
            List of dictionaries
        """
        return [
            {
                'id_oferta': o.id_oferta,
                'etapa': o.etapa,
                'estatus': o.estatus,
                'fecha_hora': o.fecha_hora.isoformat() if o.fecha_hora else None,
                'fk_persona': o.fk_persona,
                'fk_usuario_creacion': o.fk_usuario_creacion,
                'precio_moto': float(o.precio_moto) if o.precio_moto else None,
                'monto_financiar': float(o.monto_financiar) if o.monto_financiar else None,
            }
            for o in ofertas
        ]

    def _transform_oferta_detail_to_dict(self, oferta: Oferta) -> Dict[str, Any]:
        """
        Transform Oferta instance to detailed dictionary format.

        Args:
            oferta: Oferta instance

        Returns:
            Dictionary with detailed oferta information
        """
        return {
            'id_oferta': oferta.id_oferta,
            'etapa': oferta.etapa,
            'estatus': oferta.estatus,
            'fecha_hora': oferta.fecha_hora.isoformat() if oferta.fecha_hora else None,
            'fk_persona': oferta.fk_persona,
            'fk_usuario_creacion': oferta.fk_usuario_creacion,
            'numero_promotor': oferta.numero_promotor,
            'modelo_moto': oferta.modelo_moto,
            'marca_moto': oferta.marca_moto,
            'precio_moto': float(oferta.precio_moto) if oferta.precio_moto else None,
            'enganche': float(oferta.enganche) if oferta.enganche else None,
            'monto_financiar': float(oferta.monto_financiar) if oferta.monto_financiar else None,
            'semanas': oferta.semanas,
        }
