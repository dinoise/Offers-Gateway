"""
RBAC Filter for Row-Level Security.

Applies dynamic SQL filters based on user's role hierarchy without modifying the database.
Includes dynamic role lookup from database when not provided in context.
"""

import json
import base64
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from fastapi import Header, HTTPException, status
from sqlalchemy import select, Select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import and_, or_

from app.core.config import settings
from app.core.logging import get_logger
from app.core.rbac_config import RBACConfig, get_rbac_config
from app.models import Oferta, Usuario, Sucursal, Distribuidor

logger = get_logger(__name__)


async def extract_rbac_filters(
    x_rbac_filters: str | None = Header(None, alias="X-RBAC-Filters")
) -> Dict[str, Any]:
    """
    Extract and decode RBAC filters from request header.

    FastAPI dependency that extracts RBAC filters sent by the agent.

    Args:
        x_rbac_filters: Base64-encoded JSON with RBAC filters

    Returns:
        Dict with RBAC filters

    Raises:
        HTTPException: If filters are missing or invalid
    """
    if not x_rbac_filters:
        logger.warning("Missing X-RBAC-Filters header")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing RBAC filters. Please ensure you're authenticated."
        )

    try:
        # Decode base64 → JSON
        filters_json = base64.b64decode(x_rbac_filters).decode()
        filters = json.loads(filters_json)

        # Validate required fields - only username is truly required
        # hierarchy_level can be looked up from DB
        if 'username' not in filters:
            raise ValueError("Missing required field: username")

        logger.debug(f"Decoded RBAC filters: hierarchy_level={filters.get('hierarchy_level', 'auto')}")

        return filters

    except Exception as e:
        logger.error(f"Failed to decode RBAC filters: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid RBAC filters: {str(e)}"
        )


class RBACFilter:
    """
    Applies Row-Level Security filters to SQLAlchemy queries.

    Filters data based on user's hierarchy level without creating new tables.
    Performs dynamic role lookup from database if not provided in context.
    """

    def __init__(
        self,
        rbac_context: Dict[str, Any],
        db: Optional[AsyncSession] = None,
        rbac_config: Optional[RBACConfig] = None
    ):
        """
        Initialize RBAC filter.

        Args:
            rbac_context: Dict with user's RBAC context (from extract_rbac_filters)
            db: Optional AsyncSession for dynamic role lookup
            rbac_config: RBAC configuration instance (uses singleton if not provided)
        """
        self.db = db
        self.rbac_config = rbac_config or get_rbac_config()
        self.username = rbac_context.get('username')
        self.hierarchy_level = rbac_context.get('hierarchy_level')
        self.data_scope = rbac_context.get('data_scope')
        self.geographic_scope = rbac_context.get('geographic_scope')
        self.role_ids = rbac_context.get('role_ids', [])

        # These will be populated from DB if needed
        self.user_pk: Optional[int] = None
        self.sucursal_id: Optional[int] = None
        self.distribuidor_id: Optional[int] = None

        logger.debug(
            f"RBACFilter initialized: username={self.username}, "
            f"level={self.hierarchy_level or 'auto'}, scope={self.data_scope or 'auto'}"
        )

    async def _load_user_context_from_db(self):
        """
        Load user context from database if not provided in RBAC context.

        Queries Usuario table to get:
        - pk_usuario
        - fk_rol → hierarchy_level
        - fk_sucursal → sucursal_id
        - sucursal.fk_distribuidor → distribuidor_id
        """
        if not self.db:
            logger.warning("No database session provided, cannot load user context")
            return

        try:
            # Query user with joined sucursal
            result = await self.db.execute(
                select(Usuario, Sucursal)
                .outerjoin(Sucursal, Usuario.fk_sucursal == Sucursal.pk_sucursal)
                .where(Usuario.usuario == self.username)
            )
            row = result.first()

            if not row:
                logger.warning(f"Usuario '{self.username}' not found in database")
                self.hierarchy_level = self.hierarchy_level or 9
                return

            usuario, sucursal = row

            # Store user context
            self.user_pk = usuario.pk_usuario
            self.sucursal_id = usuario.fk_sucursal

            if sucursal:
                self.distribuidor_id = sucursal.fk_distribuidor

            # Calculate hierarchy level if not provided
            if not self.hierarchy_level:
                role_ids = [usuario.fk_rol] if usuario.fk_rol else []
                self.hierarchy_level = self.rbac_config.get_hierarchy_level(role_ids)
                self.role_ids = role_ids

            # Calculate data scope if not provided
            if not self.data_scope:
                self.data_scope = self.rbac_config.get_data_scope(
                    self.role_ids or [usuario.fk_rol] if usuario.fk_rol else []
                )

            # Calculate geographic scope if not provided
            if not self.geographic_scope:
                self.geographic_scope = self.rbac_config.get_geographic_scope_level(
                    self.role_ids or [usuario.fk_rol] if usuario.fk_rol else []
                )

            logger.info(
                f"Loaded user context from DB: user_pk={self.user_pk}, "
                f"role={usuario.fk_rol}, level={self.hierarchy_level}, "
                f"sucursal={self.sucursal_id}, distribuidor={self.distribuidor_id}"
            )

        except Exception as e:
            logger.error(f"Error loading user context from DB: {e}")
            self.hierarchy_level = self.hierarchy_level or 9

    async def apply_to_ofertas_query(self, stmt: Select) -> Select:
        """
        Apply RLS filters to an Oferta query.

        Args:
            stmt: Base SELECT statement for Oferta

        Returns:
            Modified SELECT statement with RLS filters applied
        """
        # Load user context from DB if needed
        if not self.hierarchy_level or not self.user_pk:
            await self._load_user_context_from_db()

        logger.info(f"Applying RLS for hierarchy level {self.hierarchy_level}")

        # Level 1-2: Full access (no filters)
        if self.hierarchy_level in [1, 2]:
            logger.info("✅ Full access granted (level 1-2)")
            return stmt

        # Level 3-4: Regional/Divisional filtering
        if self.hierarchy_level in [3, 4]:
            logger.info("🔒 Applying regional/divisional filters")
            return await self._apply_regional_filter(stmt)

        # Level 5-6: Supervision (multi-branch)
        if self.hierarchy_level in [5, 6]:
            logger.info("🔒 Applying supervisory filters")
            return await self._apply_supervisory_filter(stmt)

        # Level 7: Functional area (by etapa/rol)
        if self.hierarchy_level == 7:
            logger.info("🔒 Applying functional area filters")
            return await self._apply_functional_filter(stmt)

        # Level 8-9: Only own data
        logger.info("🔒 Applying personal data filters")
        return self._apply_personal_filter(stmt)

    async def _apply_regional_filter(self, stmt: Select) -> Select:
        """
        Filter by region/division (Levels 3-4).

        User can see ofertas from their assigned distribuidor (region/division).
        Uses distribuidor as the regional grouping.
        """
        if not self.distribuidor_id:
            logger.warning("No distribuidor_id found, falling back to personal filter")
            return self._apply_personal_filter(stmt)

        # Filter by distribuidor through sucursal
        # Oferta → Usuario (creator) → Sucursal → Distribuidor
        stmt = stmt.join(
            Usuario, Oferta.fk_usuario_creacion == Usuario.pk_usuario
        ).join(
            Sucursal, Usuario.fk_sucursal == Sucursal.pk_sucursal
        ).where(
            Sucursal.fk_distribuidor == self.distribuidor_id
        )

        logger.info(f"✅ Regional filter applied for distribuidor_id={self.distribuidor_id}")
        return stmt

    async def _apply_supervisory_filter(self, stmt: Select) -> Select:
        """
        Filter by supervised branches (Levels 5-6).

        User can see ofertas from their sucursal (branch).
        Supervisors see all ofertas from users in their branch.
        """
        if not self.sucursal_id:
            logger.warning("No sucursal_id found, falling back to personal filter")
            return self._apply_personal_filter(stmt)

        # Filter by sucursal through usuario
        # Oferta → Usuario (creator) → Sucursal
        stmt = stmt.join(
            Usuario, Oferta.fk_usuario_creacion == Usuario.pk_usuario
        ).where(
            Usuario.fk_sucursal == self.sucursal_id
        )

        logger.info(f"✅ Supervisory filter applied for sucursal_id={self.sucursal_id}")
        return stmt

    async def _apply_functional_filter(self, stmt: Select) -> Select:
        """
        Filter by functional area (Level 7).

        Analysts can see ofertas from their sucursal.
        For now, same as supervisory but could be extended with etapa-based filtering.
        """
        # For analysts, we apply branch-level filtering
        # This could be extended to filter by specific etapas based on role

        if not self.sucursal_id:
            logger.warning("No sucursal_id found, falling back to personal filter")
            return self._apply_personal_filter(stmt)

        stmt = stmt.join(
            Usuario, Oferta.fk_usuario_creacion == Usuario.pk_usuario
        ).where(
            Usuario.fk_sucursal == self.sucursal_id
        )

        logger.info(f"✅ Functional filter applied for sucursal_id={self.sucursal_id}")
        return stmt

    def _apply_personal_filter(self, stmt: Select) -> Select:
        """
        Filter to only user's own ofertas (Levels 8-9).

        Most restrictive - user only sees ofertas they created.
        """
        if self.user_pk:
            # Use already loaded user_pk
            stmt = stmt.where(Oferta.fk_usuario_creacion == self.user_pk)
        else:
            # Fallback to subquery (less efficient but works without DB session)
            user_subq = (
                select(Usuario.pk_usuario)
                .where(Usuario.usuario == self.username)
                .scalar_subquery()
            )
            stmt = stmt.where(Oferta.fk_usuario_creacion == user_subq)

        logger.info(f"✅ Personal filter applied for username={self.username}")
        return stmt

    def get_filter_summary(self) -> Dict[str, Any]:
        """
        Get summary of applied filters for logging/auditing.

        Returns:
            Dict with filter summary
        """
        return {
            'username': self.username,
            'hierarchy_level': self.hierarchy_level,
            'data_scope': self.data_scope,
            'geographic_scope': self.geographic_scope,
            'filter_type': self._get_filter_type_name(),
            'user_pk': self.user_pk,
            'sucursal_id': self.sucursal_id,
            'distribuidor_id': self.distribuidor_id,
        }

    def _get_filter_type_name(self) -> str:
        """Get human-readable filter type name."""
        if self.hierarchy_level in [1, 2]:
            return "full_access"
        elif self.hierarchy_level in [3, 4]:
            return "regional"
        elif self.hierarchy_level in [5, 6]:
            return "supervisory"
        elif self.hierarchy_level == 7:
            return "functional"
        else:
            return "personal"
