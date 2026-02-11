"""
RBAC Service - Business Logic Layer.

Handles business logic for RBAC operations including user context retrieval
and access validation.
"""

from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException

from app.repositories.rbac_repository import RBACRepository
from app.repositories.oferta_repository import OfertaRepository
from app.core.rbac.rbac_filter import RBACFilter
from app.core.logging import get_logger
from app.core.rbac_config import RBACConfig, get_rbac_config
from app.core.config import settings
from app.schemas.rbac import (
    RBACContext,
    RBACContextResponse,
    AccessValidation,
    AccessValidationResponse,
    NivelAsignado,
    RegionalInfo,
    DivisionalInfo,
    RolInfo,
    OfertasResumen
)

logger = get_logger(__name__)

# Check if running in production (Regional/Divisional only exist in prod)
_is_production = settings.environment.lower() in ("production", "prod")


class RBACService:
    """Service for RBAC business logic."""

    def __init__(
        self,
        db: AsyncSession,
        rbac_config: Optional[RBACConfig] = None
    ):
        """
        Initialize service with database session and configuration.

        Args:
            db: AsyncSession for database operations
            rbac_config: RBAC configuration instance (uses singleton if not provided)
                        Handles both role-based and geographic-based hierarchy levels
        """
        self.db = db
        self.repository = RBACRepository(db)
        self.oferta_repository = OfertaRepository(db)
        self.rbac_config = rbac_config or get_rbac_config()

    async def get_user_context(self, username: str) -> RBACContextResponse:
        """
        Get complete RBAC context for a username.

        Retrieves user information from database and calculates hierarchy level,
        data scope, and geographic scope based on role.

        Args:
            username: Username to lookup

        Returns:
            RBACContextResponse with user context

        Raises:
            HTTPException: 404 if user not found
        """
        logger.info(f"Fetching RBAC context for username: {username}")

        # Get user with sucursal and rol from repository (dynamic rol info)
        user_data = await self.repository.get_user_with_sucursal_and_rol(username)

        if not user_data:
            logger.warning(f"Usuario '{username}' not found in database")
            raise HTTPException(
                status_code=404,
                detail=f"Usuario '{username}' not found"
            )

        usuario, sucursal, rol = user_data

        # 1. Get hierarchy level from role (level is hardcoded, name from DB)
        role_ids = [usuario.fk_rol] if usuario.fk_rol else []
        role_hierarchy_level = self.rbac_config.get_hierarchy_level(role_ids)

        # Role name now comes from DB (dynamic)
        role_name = rol.rol_nombre if rol else "Sin Rol"

        # Build RolInfo with dynamic data from DB + hardcoded level
        rol_info = None
        if rol:
            rol_info = RolInfo(
                pk_rol=rol.pk_rol,
                rol_nombre=rol.rol_nombre,
                rol_descripcion=rol.rol_descripcion,
                estatus=rol.estatus,
                hierarchy_level=role_hierarchy_level,
            )

        # 2. Get geographic level assignment (usuario_nivel) with regional/divisional
        nivel_data = await self.repository.get_usuario_nivel(usuario.pk_usuario)
        nivel_geografico = None
        geo_hierarchy_level = None

        if nivel_data:
            # Unpack based on environment
            if _is_production:
                usuario_nivel, entidad, nivel, regional, divisional = nivel_data
            else:
                usuario_nivel, entidad, nivel = nivel_data
                regional = None
                divisional = None

            # Use nivel.orden for dynamic hierarchy conversion (preferred)
            # Falls back to fk_nivel mapping if orden is None
            geo_hierarchy_level = self.rbac_config.map_nivel_to_hierarchy(
                fk_nivel=entidad.fk_nivel,
                orden=nivel.orden  # Dynamic from DB!
            )

            # Build regional info if available (production only)
            regional_info = None
            if regional:
                regional_info = RegionalInfo(
                    id_regional=regional.id_regional,
                    nombre=regional.nombre,
                    clave=regional.clave,
                    estatus=regional.estatus,
                    fk_divisional=regional.fk_divisional,
                    divisional=None,
                )

            # Build divisional info if available (production only)
            divisional_info = None
            if divisional:
                divisional_info = DivisionalInfo(
                    id_divisional=divisional.id_divisional,
                    nombre=divisional.nombre,
                    clave=divisional.clave,
                    estatus=divisional.estatus,
                )
                # Also add divisional to regional if both exist
                if regional_info:
                    regional_info.divisional = divisional_info

            # Get FK values (only available in production)
            fk_regional = getattr(usuario_nivel, 'fk_regional', None) if _is_production else None
            fk_divisional = getattr(usuario_nivel, 'fk_divisional', None) if _is_production else None

            nivel_geografico = NivelAsignado(
                id_entidad=entidad.id_entidad,
                nombre_entidad=entidad.nombre,
                fk_nivel=entidad.fk_nivel,
                nivel_nombre=nivel.nombre,
                nivel_orden=nivel.orden,  # Dynamic hierarchy source
                hierarchy_level_geografico=geo_hierarchy_level,
                id_parent=entidad.id_parent,
                fk_regional=fk_regional,
                fk_divisional=fk_divisional,
                regional=regional_info,
                divisional=divisional_info,
            )

            regional_name = regional.nombre if regional else "N/A"
            divisional_name = divisional.nombre if divisional else "N/A"
            logger.info(
                f"Geographic assignment found: {entidad.nombre} "
                f"(nivel={nivel.nombre}, geo_level={geo_hierarchy_level}, "
                f"regional={regional_name}, divisional={divisional_name})"
            )

        # 3. Combine role and geographic levels
        final_hierarchy_level, level_source = self.rbac_config.combine_hierarchy_levels(
            role_hierarchy_level,
            geo_hierarchy_level,
            strategy="priority_geographic"  # Use geographic if available
        )

        # 4. Calculate data and geographic scope based on final level
        data_scope = self.rbac_config.get_data_scope([usuario.fk_rol] if usuario.fk_rol else [])
        geographic_scope = self.rbac_config.get_geographic_scope_level([usuario.fk_rol] if usuario.fk_rol else [])

        # 5. Get ofertas summary with RBAC
        rbac_context = {
            'username': username,
            'user_pk': usuario.pk_usuario,
            'hierarchy_level': final_hierarchy_level,
            'data_scope': data_scope,
            'geographic_scope': geographic_scope,
            'role_ids': [usuario.fk_rol] if usuario.fk_rol else [],
            'sucursal_id': usuario.fk_sucursal,
            'distribuidor_id': sucursal.fk_distribuidor if sucursal else None,
        }
        ofertas_resumen = await self._build_ofertas_resumen(rbac_context)

        # Build RBAC context
        context = RBACContext(
            username=username,
            user_pk=usuario.pk_usuario,
            role_id=usuario.fk_rol,
            role_name=role_name,
            rol_info=rol_info,  # Dynamic role info from DB
            hierarchy_level=final_hierarchy_level,
            hierarchy_level_source=level_source,
            hierarchy_level_role=role_hierarchy_level,
            hierarchy_level_geografico=geo_hierarchy_level,
            data_scope=data_scope,
            geographic_scope=geographic_scope,
            sucursal_id=usuario.fk_sucursal,
            distribuidor_id=sucursal.fk_distribuidor if sucursal else None,
            nivel_asignado=nivel_geografico,
            estatus=usuario.estatus,
            ofertas_resumen=ofertas_resumen,
        )

        logger.info(
            f"RBAC context retrieved: {username} → "
            f"final_level={final_hierarchy_level} (source={level_source}), "
            f"role_level={role_hierarchy_level}, geo_level={geo_hierarchy_level}, "
            f"role={role_name}, sucursal={usuario.fk_sucursal}"
        )

        return RBACContextResponse(
            status="success",
            data=context
        )

    async def _build_ofertas_resumen(self, rbac_context: dict) -> OfertasResumen:
        """
        Build ofertas summary applying RBAC hierarchy filters.

        Uses the same RBACFilter as /ofertas/stats/by-etapa so results
        are consistent with the user's hierarchy level:
        - Level 1-2: All ofertas in the organization
        - Level 3-4: Ofertas from their region
        - Level 5-6: Ofertas from their branch
        - Level 8-9: Only their own ofertas

        Args:
            rbac_context: Dict with RBAC context (username, hierarchy_level, etc.)

        Returns:
            OfertasResumen with stats by etapa and totals
        """
        rbac = RBACFilter(rbac_context, db=self.db)

        # Get ofertas count by etapa (with RBAC)
        stats_stmt = self.oferta_repository.build_stats_query()
        stats_stmt = await rbac.apply_to_ofertas_query(stats_stmt)
        stats_result = await self.oferta_repository.get_stats_by_etapa(stats_stmt)
        ofertas_por_etapa = {
            row.etapa or 'Sin etapa': row.count for row in stats_result
        }
        total = sum(ofertas_por_etapa.values())

        return OfertasResumen(
            ofertas_por_etapa=ofertas_por_etapa,
            total_ofertas_activas=total
        )

    async def validate_user_access(
        self,
        username: str,
        resource_type: str = "ofertas"
    ) -> AccessValidationResponse:
        """
        Validate if user has access to a specific resource type.

        Args:
            username: Username to validate
            resource_type: Type of resource (ofertas, personas, financial_data, etc.)

        Returns:
            AccessValidationResponse with validation result

        Raises:
            HTTPException: 404 if user not found
        """
        logger.info(f"Validating access for {username} to resource {resource_type}")

        # Get user role from repository
        role_id = await self.repository.get_user_role(username)

        if role_id is None:
            logger.warning(f"Usuario '{username}' not found in database")
            raise HTTPException(
                status_code=404,
                detail=f"Usuario '{username}' not found"
            )

        # Calculate access
        role_ids = [role_id] if role_id else []
        hierarchy_level = self.rbac_config.get_hierarchy_level(role_ids)
        has_access = self.rbac_config.can_access_resource(role_ids, resource_type)

        # Build validation result
        message = f"User {'has' if has_access else 'does not have'} access to {resource_type}"

        validation = AccessValidation(
            username=username,
            resource_type=resource_type,
            has_access=has_access,
            hierarchy_level=hierarchy_level,
            message=message
        )

        logger.info(
            f"Access validation: {username} {'HAS' if has_access else 'DOES NOT HAVE'} "
            f"access to {resource_type}"
        )

        return AccessValidationResponse(
            status="success" if has_access else "forbidden",
            data=validation
        )
