"""
Oferta Service - Business Logic Layer.

Handles business logic for Oferta operations including RBAC enforcement.
"""

from typing import List, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from sqlalchemy.sql import Select
from fastapi import HTTPException

from app.repositories import OfertaRepository
from app.core.rbac import RBACFilter
from app.core.logging import get_logger
from app.models import Oferta
from app.models.usuario import Usuario
from app.models.complementarios import Sucursal, Distribuidor
from app.models.persona import Persona
from app.schemas.oferta import (
    OfertaSummary,
    OfertaDetail,
    OfertaListResponse,
    OfertaDetailResponse,
    OfertaStatsResponse,
    ReembolsoPendienteItem,
    ReembolsoPendienteResponse,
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
        sucursal_nombre: Optional[str] = None,
        cliente_nombre: Optional[str] = None,
        distribuidor_nombre: Optional[str] = None,
        fecha_desde: Optional[str] = None,
        fecha_hasta: Optional[str] = None,
        monto_min: Optional[float] = None,
        monto_max: Optional[float] = None,
        limit: int = 50,
        offset: int = 0
    ) -> OfertaListResponse:
        """
        Get ofertas with dynamic filtering and RBAC.

        Single method handles all query types - RBAC applied automatically.

        Args:
            etapa: Filter by etapa (optional)
            estatus: Filter by estatus (optional)
            sucursal_nombre: Search by sucursal name (requires level 1-4)
            cliente_nombre: Search by client name (all levels)
            distribuidor_nombre: Search by distribuidor name (requires level 1-4)
            fecha_desde: Start date filter (YYYY-MM-DD)
            fecha_hasta: End date filter (YYYY-MM-DD)
            monto_min: Minimum amount filter
            monto_max: Maximum amount filter
            limit: Maximum number of results
            offset: Offset for pagination

        Returns:
            OfertaListResponse with validated data

        Raises:
            HTTPException: 403 if insufficient permissions, 404 if entity not found
        """
        logger.info(
            f"Getting ofertas: user={self.username}, level={self.hierarchy_level}, "
            f"etapa={etapa}, sucursal={sucursal_nombre}, cliente={cliente_nombre}, "
            f"fecha_desde={fecha_desde}, monto_min={monto_min}"
        )

        # 1. Build base query
        stmt = self.repository.build_base_query()

        # 2. Apply basic filters
        if etapa:
            stmt = self.repository.add_etapa_filter(stmt, etapa)
        if estatus:
            stmt = self.repository.add_estatus_filter(stmt, estatus)
        else:
            stmt = self.repository.add_estatus_filter(stmt)  # Default estatus=1

        # 3. Apply advanced filters (with permission validation)
        if sucursal_nombre:
            stmt = await self._apply_sucursal_filter(stmt, sucursal_nombre)

        if cliente_nombre:
            stmt = await self._apply_cliente_filter(stmt, cliente_nombre)

        if distribuidor_nombre:
            stmt = await self._apply_distribuidor_filter(stmt, distribuidor_nombre)

        # 4. Apply date filters
        if fecha_desde or fecha_hasta:
            stmt = self._apply_date_filter(stmt, fecha_desde, fecha_hasta)

        # 5. Apply amount filters
        if monto_min or monto_max:
            stmt = self._apply_amount_filter(stmt, monto_min, monto_max)

        # 6. Apply RBAC filters (Row-Level Security) - AUTOMATIC
        stmt = await self.rbac.apply_to_ofertas_query(stmt)

        # 7. Apply pagination
        stmt = stmt.offset(offset).limit(limit)

        # 8. Execute query via repository
        ofertas = await self.repository.get_all(stmt, limit=limit)

        logger.info(
            f"✅ Returned {len(ofertas)} ofertas for {self.username} "
            f"(level {self.hierarchy_level}, filter: {self.rbac.get_filter_summary()['filter_type']})"
        )

        # 9. Transform to Pydantic models with user-friendly data
        ofertas_data = [self._transform_oferta_summary(oferta) for oferta in ofertas]

        # 10. Build RBAC filters info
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

        # Transform to Pydantic model with user-friendly data
        oferta_data = self._transform_oferta_detail(oferta)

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

    async def get_reembolsos_pendientes(
        self,
        limit: int = 10,
        offset: int = 0
    ) -> ReembolsoPendienteResponse:
        """
        Get ofertas pending reimbursement with totals.

        Returns paginated list of ofertas in etapa 'Pendiente de Reembolso'
        with individual amounts and aggregated total debt.
        Totals (cantidad, total_deuda) always reflect ALL matching ofertas,
        regardless of pagination.

        Args:
            limit: Maximum number of ofertas to return
            offset: Offset for pagination

        Returns:
            ReembolsoPendienteResponse with ofertas detail and total_deuda
        """
        logger.info(
            f"Getting reembolsos pendientes: user={self.username}, "
            f"level={self.hierarchy_level}, limit={limit}, offset={offset}"
        )

        # 1. Build paginated query for individual ofertas
        stmt = self.repository.build_base_query()
        stmt = self.repository.add_etapa_filter(stmt, "Pendiente de Reembolso")
        stmt = self.repository.add_estatus_filter(stmt)  # Default estatus=1
        stmt = await self.rbac.apply_to_ofertas_query(stmt)
        stmt = stmt.offset(offset).limit(limit)

        ofertas = await self.repository.get_all(stmt, limit=limit)

        # 2. Build aggregation query (totals across ALL matching ofertas)
        totals_stmt = self.repository.build_reembolsos_pendientes_total_query()
        totals_stmt = await self.rbac.apply_to_ofertas_query(totals_stmt)

        totals = await self.repository.get_reembolsos_totals(totals_stmt)

        logger.info(
            f"✅ Reembolsos pendientes for {self.username}: "
            f"{totals.cantidad} ofertas, total_deuda={totals.total_deuda}"
        )

        # 3. Transform ofertas to response items
        ofertas_data = [self._transform_reembolso_item(oferta) for oferta in ofertas]

        # 4. Build RBAC info
        rbac_info = RBACFiltersInfo(**self.rbac.get_filter_summary())

        return ReembolsoPendienteResponse(
            status="success",
            cantidad=int(totals.cantidad),
            total_deuda=float(totals.total_deuda),
            limit=limit,
            offset=offset,
            ofertas=ofertas_data,
            filters_applied=rbac_info
        )

    def _transform_reembolso_item(self, oferta: Oferta) -> ReembolsoPendienteItem:
        """
        Transform Oferta model to ReembolsoPendienteItem schema.

        Args:
            oferta: Oferta model instance

        Returns:
            ReembolsoPendienteItem with minimal fields for AI agent consumption
        """
        cliente_nombre = None
        if oferta.persona:
            nombre_parts = [
                oferta.persona.primer_nombre,
                oferta.persona.segundo_nombre,
                oferta.persona.apellido_paterno,
                oferta.persona.apellido_materno
            ]
            cliente_nombre = " ".join(p for p in nombre_parts if p)

        return ReembolsoPendienteItem(
            id_oferta=oferta.id_oferta,
            cliente_nombre=cliente_nombre,
            monto_financiar=float(oferta.monto_financiar) if oferta.monto_financiar else None,
        )

    # ==================== PRIVATE FILTER METHODS ====================

    async def _apply_sucursal_filter(self, stmt: Select, sucursal_nombre: str) -> Select:
        """
        Apply sucursal filter with RBAC validation.

        Permission check:
        - Level 1-2: Can search any sucursal
        - Level 3-4: Only sucursales in their distribuidor
        - Level 5-9: Access denied

        Args:
            stmt: Base SELECT statement
            sucursal_nombre: Sucursal name to search (fuzzy match)

        Returns:
            Modified SELECT statement with sucursal filter

        Raises:
            HTTPException: 403 if insufficient permissions, 404 if not found
        """
        # Validar permisos
        if self.hierarchy_level >= 5:
            raise HTTPException(
                status_code=403,
                detail="Access denied: Only directors and regional managers can filter by sucursal"
            )

        # Buscar sucursal (fuzzy match)
        sucursal_query = (
            select(Sucursal)
            .where(Sucursal.nombre_sucursal.ilike(f"%{sucursal_nombre}%"))
            .limit(1)
        )
        result = await self.db.execute(sucursal_query)
        sucursal = result.scalar_one_or_none()

        if not sucursal:
            raise HTTPException(
                status_code=404,
                detail=f"Sucursal '{sucursal_nombre}' not found"
            )

        # Para nivel 3-4: validar que pertenece a su distribuidor
        if self.hierarchy_level in [3, 4]:
            distribuidor_id = self.rbac_filters.get('distribuidor_id')
            if sucursal.fk_distribuidor != distribuidor_id:
                raise HTTPException(
                    status_code=403,
                    detail=f"Access denied: Sucursal '{sucursal.nombre_sucursal}' is not in your region"
                )

        logger.info(
            f"Applying sucursal filter: {sucursal.nombre_sucursal} "
            f"(pk={sucursal.pk_sucursal}) for {self.username}"
        )

        # Aplicar filtro: ofertas creadas por usuarios de esta sucursal
        return (
            stmt
            .outerjoin(Usuario, Oferta.fk_usuario_creacion == Usuario.pk_usuario)
            .where(Usuario.fk_sucursal == sucursal.pk_sucursal)
        )

    async def _apply_cliente_filter(self, stmt: Select, cliente_nombre: str) -> Select:
        """
        Apply cliente name filter (available to all levels).

        Intelligent fuzzy search:
        - Single word: searches in any field (OR logic)
        - Multiple words: each word must appear in some field (AND logic)

        Examples:
        - "BALDEMAR" → finds if primer_nombre LIKE '%BALDEMAR%'
        - "BALDEMAR AGUILAR" → finds if (primer_nombre LIKE '%BALDEMAR%' OR apellido LIKE '%BALDEMAR%')
                                    AND (primer_nombre LIKE '%AGUILAR%' OR apellido LIKE '%AGUILAR%')

        Args:
            stmt: Base SELECT statement
            cliente_nombre: Client name to search (can be full name with spaces)

        Returns:
            Modified SELECT statement with cliente filter
        """
        logger.info(f"Applying cliente filter: '{cliente_nombre}' for {self.username}")

        # Join Persona table (outerjoin to avoid duplicates if already joined)
        stmt = stmt.outerjoin(Persona, Oferta.fk_persona == Persona.id_persona)

        # Split search term into words and clean
        palabras = [p.strip() for p in cliente_nombre.split() if p.strip()]

        if not palabras:
            # Empty search, return unmodified
            return stmt

        # For each word, create OR condition (word can be in any field)
        # Then AND all word conditions together
        conditions = []
        for palabra in palabras:
            word_condition = or_(
                Persona.primer_nombre.ilike(f"%{palabra}%"),
                Persona.segundo_nombre.ilike(f"%{palabra}%"),
                Persona.apellido_paterno.ilike(f"%{palabra}%"),
                Persona.apellido_materno.ilike(f"%{palabra}%")
            )
            conditions.append(word_condition)

        # Apply AND logic: all words must be found
        stmt = stmt.where(*conditions)

        logger.debug(
            f"Cliente filter applied with {len(palabras)} word(s): {palabras}"
        )

        return stmt

    async def _apply_distribuidor_filter(self, stmt: Select, distribuidor_nombre: str) -> Select:
        """
        Apply distribuidor filter with RBAC validation.

        Permission check:
        - Level 1-2: Can search any distribuidor
        - Level 3-4: Only their own distribuidor
        - Level 5-9: Access denied

        Args:
            stmt: Base SELECT statement
            distribuidor_nombre: Distribuidor name to search

        Returns:
            Modified SELECT statement with distribuidor filter

        Raises:
            HTTPException: 403 if insufficient permissions, 404 if not found
        """
        # Validar permisos
        if self.hierarchy_level >= 5:
            raise HTTPException(
                status_code=403,
                detail="Access denied: Only directors and regional managers can filter by distribuidor"
            )

        # Buscar distribuidor
        dist_query = (
            select(Distribuidor)
            .where(Distribuidor.nombre_distribuidor.ilike(f"%{distribuidor_nombre}%"))
            .limit(1)
        )
        result = await self.db.execute(dist_query)
        distribuidor = result.scalar_one_or_none()

        if not distribuidor:
            raise HTTPException(
                status_code=404,
                detail=f"Distribuidor '{distribuidor_nombre}' not found"
            )

        # Para nivel 3-4: validar que es su distribuidor
        if self.hierarchy_level in [3, 4]:
            user_distribuidor_id = self.rbac_filters.get('distribuidor_id')
            if distribuidor.pk_distribuidor != user_distribuidor_id:
                raise HTTPException(
                    status_code=403,
                    detail=f"Access denied: Distribuidor '{distribuidor.nombre_distribuidor}' is not in your region"
                )

        logger.info(
            f"Applying distribuidor filter: {distribuidor.nombre_distribuidor} "
            f"(pk={distribuidor.pk_distribuidor}) for {self.username}"
        )

        # Aplicar filtro: ofertas de sucursales de este distribuidor
        return (
            stmt
            .outerjoin(Usuario, Oferta.fk_usuario_creacion == Usuario.pk_usuario)
            .outerjoin(Sucursal, Usuario.fk_sucursal == Sucursal.pk_sucursal)
            .where(Sucursal.fk_distribuidor == distribuidor.pk_distribuidor)
        )

    def _apply_date_filter(
        self,
        stmt: Select,
        fecha_desde: Optional[str],
        fecha_hasta: Optional[str]
    ) -> Select:
        """
        Apply date range filter using fecha_apertura.

        Args:
            stmt: Base SELECT statement
            fecha_desde: Start date (YYYY-MM-DD format) - when offer was opened
            fecha_hasta: End date (YYYY-MM-DD format) - when offer was opened

        Returns:
            Modified SELECT statement with date filter
        """
        if fecha_desde:
            try:
                fecha_desde_date = datetime.strptime(fecha_desde, "%Y-%m-%d").date()
                stmt = stmt.where(Oferta.fecha_apertura >= fecha_desde_date)
                logger.debug(f"Applied fecha_desde filter: {fecha_desde}")
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid fecha_desde format: {fecha_desde}. Use YYYY-MM-DD"
                )

        if fecha_hasta:
            try:
                fecha_hasta_date = datetime.strptime(fecha_hasta, "%Y-%m-%d").date()
                stmt = stmt.where(Oferta.fecha_apertura <= fecha_hasta_date)
                logger.debug(f"Applied fecha_hasta filter: {fecha_hasta}")
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid fecha_hasta format: {fecha_hasta}. Use YYYY-MM-DD"
                )

        return stmt

    def _apply_amount_filter(
        self,
        stmt: Select,
        monto_min: Optional[float],
        monto_max: Optional[float]
    ) -> Select:
        """
        Apply amount range filter.

        Args:
            stmt: Base SELECT statement
            monto_min: Minimum amount to finance
            monto_max: Maximum amount to finance

        Returns:
            Modified SELECT statement with amount filter
        """
        if monto_min is not None:
            stmt = stmt.where(Oferta.monto_financiar >= monto_min)
            logger.debug(f"Applied monto_min filter: {monto_min}")

        if monto_max is not None:
            stmt = stmt.where(Oferta.monto_financiar <= monto_max)
            logger.debug(f"Applied monto_max filter: {monto_max}")

        return stmt

    # ==================== DATA TRANSFORMATION METHODS ====================

    def _transform_oferta_summary(self, oferta: Oferta) -> OfertaSummary:
        """
        Transform Oferta model to user-friendly OfertaSummary schema.

        Maps technical fields to user-friendly fields:
        - fk_persona → cliente_id + cliente_nombre
        - fk_usuario_creacion → creado_por_id + creado_por
        - fecha_hora → fecha_creacion
        - Adds fecha_modificacion (from bitacora if available)

        Args:
            oferta: Oferta model instance

        Returns:
            OfertaSummary with user-friendly data
        """
        # Get client name
        cliente_nombre = None
        if oferta.persona:
            nombre_parts = [
                oferta.persona.primer_nombre,
                oferta.persona.segundo_nombre,
                oferta.persona.apellido_paterno,
                oferta.persona.apellido_materno
            ]
            cliente_nombre = " ".join(p for p in nombre_parts if p)

        return OfertaSummary(
            id_oferta=oferta.id_oferta,
            etapa=oferta.etapa,
            cliente_nombre=cliente_nombre,
            monto_financiar=float(oferta.monto_financiar) if oferta.monto_financiar else None
        )

    def _transform_oferta_detail(self, oferta: Oferta) -> OfertaDetail:
        """
        Transform Oferta model to user-friendly OfertaDetail schema.

        Includes all OfertaSummary fields plus additional detail fields.

        Args:
            oferta: Oferta model instance

        Returns:
            OfertaDetail with user-friendly data
        """
        # Get client name
        cliente_nombre = None
        if oferta.persona:
            nombre_parts = [
                oferta.persona.primer_nombre,
                oferta.persona.segundo_nombre,
                oferta.persona.apellido_paterno,
                oferta.persona.apellido_materno
            ]
            cliente_nombre = " ".join(p for p in nombre_parts if p)

        # Get creator name
        creado_por = None
        if oferta.usuario_creacion:
            nombre_parts = [
                oferta.usuario_creacion.primer_nombre,
                oferta.usuario_creacion.segundo_nombre,
                oferta.usuario_creacion.apellido_paterno,
                oferta.usuario_creacion.apellido_materno
            ]
            creado_por = " ".join(p for p in nombre_parts if p)

        # Get sucursal name
        sucursal_nombre = None
        if oferta.usuario_creacion and oferta.usuario_creacion.sucursal:
            sucursal_nombre = oferta.usuario_creacion.sucursal.nombre_sucursal

        return OfertaDetail(
            # Base fields
            id_oferta=oferta.id_oferta,
            etapa=oferta.etapa,
            estatus=oferta.estatus,
            fecha_hora=oferta.fecha_hora,
            # Summary fields
            cliente_id=oferta.fk_persona,
            cliente_nombre=cliente_nombre,
            creado_por_id=oferta.fk_usuario_creacion,
            creado_por=creado_por,
            fecha_creacion=oferta.fecha_hora,
            fecha_modificacion=None,  # TODO: Get from bitacora if needed
            precio_moto=float(oferta.precio_moto) if oferta.precio_moto else None,
            monto_financiar=float(oferta.monto_financiar) if oferta.monto_financiar else None,
            # Detail fields
            numero_promotor=oferta.numero_promotor,
            modelo_moto=oferta.modelo_moto,
            marca_moto=oferta.marca_moto,
            enganche=float(oferta.enganche) if oferta.enganche else None,
            semanas=oferta.semanas,
            fecha_apertura=oferta.fecha_apertura,
            fecha_primer_pago=oferta.fecha_primer_pago,
            sucursal_nombre=sucursal_nombre
        )

