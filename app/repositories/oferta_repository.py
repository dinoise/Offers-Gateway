"""
Oferta Repository - Data Access Layer.

Handles all database queries for Oferta entities.
"""

from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.sql import Select
from sqlalchemy.orm import selectinload

from app.models import Oferta
from app.models.persona import Persona
from app.models.usuario import Usuario
from app.models.complementarios import Sucursal
from app.core.logging import get_logger

logger = get_logger(__name__)


class OfertaRepository:
    """Repository for Oferta data access."""

    def __init__(self, db: AsyncSession):
        """
        Initialize repository with database session.

        Args:
            db: AsyncSession for database operations
        """
        self.db = db

    async def get_all(
        self,
        stmt: Select,
        limit: int = 50
    ) -> List[Oferta]:
        """
        Get all ofertas matching the query.

        Args:
            stmt: SQLAlchemy SELECT statement (may include filters)
            limit: Maximum number of results

        Returns:
            List of Oferta instances
        """
        stmt = stmt.limit(limit)
        result = await self.db.execute(stmt)
        ofertas = result.scalars().all()

        logger.debug(f"Retrieved {len(ofertas)} ofertas from database")
        return ofertas

    async def get_by_id(
        self,
        stmt: Select
    ) -> Optional[Oferta]:
        """
        Get a single oferta by ID.

        Args:
            stmt: SQLAlchemy SELECT statement with ID filter

        Returns:
            Oferta instance or None if not found
        """
        result = await self.db.execute(stmt)
        oferta = result.scalar_one_or_none()

        logger.debug(f"Retrieved oferta: {oferta.id_oferta if oferta else 'not found'}")
        return oferta

    async def get_stats_by_etapa(
        self,
        stmt: Select
    ) -> List[tuple]:
        """
        Get statistics grouped by etapa.

        Args:
            stmt: SQLAlchemy SELECT statement with grouping

        Returns:
            List of tuples (etapa, count)
        """
        result = await self.db.execute(stmt)
        stats = result.all()

        logger.debug(f"Retrieved stats for {len(stats)} etapas")
        return stats

    def build_base_query(self) -> Select:
        """
        Build base SELECT query for Oferta with eager loading of relationships.

        Eager loads:
        - persona (client) for cliente_nombre
        - usuario_creacion (creator) for creado_por
        - usuario_creacion.sucursal for sucursal_nombre

        Returns:
            Base SELECT statement with eager loading
        """
        return (
            select(Oferta)
            .options(
                selectinload(Oferta.persona),
                selectinload(Oferta.usuario_creacion).selectinload(Usuario.sucursal)
            )
        )

    def add_etapa_filter(self, stmt: Select, etapa: str) -> Select:
        """
        Add etapa filter to query.

        Args:
            stmt: Base SELECT statement
            etapa: Etapa value to filter by

        Returns:
            Modified SELECT statement
        """
        return stmt.where(Oferta.etapa == etapa)

    def add_estatus_filter(self, stmt: Select, estatus: str = "1") -> Select:
        """
        Add estatus filter to query.

        Args:
            stmt: Base SELECT statement
            estatus: Estatus value to filter by

        Returns:
            Modified SELECT statement
        """
        return stmt.where(Oferta.estatus == estatus)

    def add_id_filter(self, stmt: Select, id_oferta: int) -> Select:
        """
        Add ID filter to query.

        Args:
            stmt: Base SELECT statement
            id_oferta: Oferta ID to filter by

        Returns:
            Modified SELECT statement
        """
        return stmt.where(Oferta.id_oferta == id_oferta)

    def build_user_ofertas_stats_query(self, user_pk: int) -> Select:
        """
        Build query to count active ofertas grouped by etapa for a specific user.

        Args:
            user_pk: Primary key of the user

        Returns:
            SELECT statement with etapa and count, grouped by etapa
        """
        return (
            select(Oferta.etapa, func.count(Oferta.id_oferta).label('count'))
            .where(Oferta.fk_usuario_creacion == user_pk)
            .where(Oferta.estatus == "1")
            .group_by(Oferta.etapa)
        )

    def build_user_ofertas_totals_query(self, user_pk: int) -> Select:
        """
        Build query to get count and sum of monto_financiar
        for all active ofertas of a specific user.

        Args:
            user_pk: Primary key of the user

        Returns:
            SELECT statement with COUNT and SUM aggregations
        """
        return (
            select(
                func.count(Oferta.id_oferta).label('total'),
                func.coalesce(func.sum(Oferta.monto_financiar), 0).label('monto_total')
            )
            .where(Oferta.fk_usuario_creacion == user_pk)
            .where(Oferta.estatus == "1")
        )
    
    def build_reembolsos_pendientes_total_query(self) -> Select:
        """
        Build query to get count and sum of monto_financiar
        for ofertas in etapa 'PENDIENTE DE REEMBOLSO'.

        Returns:
            SELECT statement with COUNT and SUM aggregations
        """
        return (
            select(
                func.count(Oferta.id_oferta).label('cantidad'),
                func.coalesce(func.sum(Oferta.monto_financiar), 0).label('total_deuda')
            )
            .where(Oferta.etapa == "PENDIENTE DE REEMBOLSO")
            .where(Oferta.estatus == "1")
        )

    async def get_reembolsos_totals(self, stmt: Select) -> tuple:
        """
        Execute aggregation query for reembolsos pendientes.

        Args:
            stmt: SELECT statement with COUNT/SUM

        Returns:
            Tuple with (cantidad, total_deuda)
        """
        result = await self.db.execute(stmt)
        row = result.one()
        logger.debug(f"Reembolsos pendientes: cantidad={row.cantidad}, total={row.total_deuda}")
        return row

    def build_stats_query(self) -> Select:
        """
        Build query for statistics grouped by etapa.

        Returns:
            SELECT statement with grouping
        """
        return (
            select(Oferta.etapa, func.count(Oferta.id_oferta).label('count'))
            .group_by(Oferta.etapa)
        )
