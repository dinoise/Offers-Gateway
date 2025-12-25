"""
RBAC Service - Business Logic Layer.

Handles business logic for RBAC operations including user context retrieval
and access validation.
"""

from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.rbac_repository import RBACRepository
from app.core.logging import get_logger
from app.core.rbac_config import RBACConfig, get_rbac_config
from app.core.nivel_config import NivelConfig, get_nivel_config
from app.schemas.rbac import (
    RBACContext,
    RBACContextResponse,
    AccessValidation,
    AccessValidationResponse
)
from app.schemas.base import ErrorResponse

logger = get_logger(__name__)


class RBACService:
    """Service for RBAC business logic."""

    def __init__(
        self,
        db: AsyncSession,
        rbac_config: Optional[RBACConfig] = None,
        nivel_config: Optional[NivelConfig] = None
    ):
        """
        Initialize service with database session and configurations.

        Args:
            db: AsyncSession for database operations
            rbac_config: RBAC configuration instance (uses singleton if not provided)
            nivel_config: Nivel configuration instance (uses singleton if not provided)
        """
        self.db = db
        self.repository = RBACRepository(db)
        self.rbac_config = rbac_config or get_rbac_config()
        self.nivel_config = nivel_config or get_nivel_config()

    async def get_user_context(self, username: str) -> RBACContextResponse | ErrorResponse:
        """
        Get complete RBAC context for a username.

        Retrieves user information from database and calculates hierarchy level,
        data scope, and geographic scope based on role.

        Args:
            username: Username to lookup

        Returns:
            RBACContextResponse with user context or ErrorResponse if not found
        """
        logger.info(f"Fetching RBAC context for username: {username}")

        # Get user with sucursal from repository
        user_data = await self.repository.get_user_with_sucursal(username)

        if not user_data:
            logger.warning(f"Usuario '{username}' not found in database")
            return ErrorResponse(
                status="error",
                message=f"Usuario '{username}' not found"
            )

        usuario, sucursal = user_data

        # 1. Get hierarchy level from role
        role_ids = [usuario.fk_rol] if usuario.fk_rol else []
        role_hierarchy_level = self.rbac_config.get_hierarchy_level(role_ids)
        role_name = self.rbac_config.get_role_name(usuario.fk_rol) if usuario.fk_rol else "Unknown"

        # 2. Get geographic level assignment (usuario_nivel)
        nivel_data = await self.repository.get_usuario_nivel(usuario.pk_usuario)
        nivel_geografico = None
        geo_hierarchy_level = None

        if nivel_data:
            usuario_nivel, entidad, nivel = nivel_data
            geo_hierarchy_level = self.nivel_config.map_nivel_to_hierarchy(entidad.fk_nivel)

            nivel_geografico = {
                "id_entidad": entidad.id_entidad,
                "nombre_entidad": entidad.nombre,
                "fk_nivel": entidad.fk_nivel,
                "nivel_nombre": nivel.nombre,
                "hierarchy_level_geografico": geo_hierarchy_level,
                "id_parent": entidad.id_parent,
            }

            logger.info(
                f"Geographic assignment found: {entidad.nombre} "
                f"(nivel={nivel.nombre}, geo_level={geo_hierarchy_level})"
            )

        # 3. Combine role and geographic levels
        final_hierarchy_level, level_source = self.nivel_config.combine_hierarchy_levels(
            role_hierarchy_level,
            geo_hierarchy_level,
            strategy="priority_geographic"  # Use geographic if available
        )

        # 4. Calculate data and geographic scope based on final level
        data_scope = self.rbac_config.get_data_scope([usuario.fk_rol] if usuario.fk_rol else [])
        geographic_scope = self.rbac_config.get_geographic_scope_level([usuario.fk_rol] if usuario.fk_rol else [])

        # Build RBAC context
        context = RBACContext(
            username=username,
            user_pk=usuario.pk_usuario,
            role_id=usuario.fk_rol,
            role_name=role_name,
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

    async def validate_user_access(
        self,
        username: str,
        resource_type: str = "ofertas"
    ) -> AccessValidationResponse | ErrorResponse:
        """
        Validate if user has access to a specific resource type.

        Args:
            username: Username to validate
            resource_type: Type of resource (ofertas, personas, financial_data, etc.)

        Returns:
            AccessValidationResponse with validation result or ErrorResponse
        """
        logger.info(f"Validating access for {username} to resource {resource_type}")

        # Get user role from repository
        role_id = await self.repository.get_user_role(username)

        if role_id is None:
            logger.warning(f"Usuario '{username}' not found in database")
            return ErrorResponse(
                status="error",
                message=f"Usuario '{username}' not found"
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
