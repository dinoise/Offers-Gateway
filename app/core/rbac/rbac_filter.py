"""
RBAC Filter for Row-Level Security.

Applies dynamic SQL filters based on user's role hierarchy without modifying the database.
Includes dynamic role lookup from database when not provided in context.
"""

import json
import base64
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from fastapi import Header, HTTPException, status, Depends
from sqlalchemy import select, Select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import and_, or_

from app.core.config import settings
from app.core.database import get_db
from app.core.logging import get_logger
from app.core.rbac_config import RBACConfig, get_rbac_config
from app.models import Oferta, Usuario, Sucursal, Distribuidor

logger = get_logger(__name__)


async def extract_rbac_filters(
    x_rbac_filters: str | None = Header(None, alias="X-RBAC-Filters"),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Extract, decode, and VALIDATE RBAC filters against database.

    Security implementation:
    1. Decode base64 header (UTF-8 encoding)
    2. Auto-extract 'data' field if full response sent
    3. Extract username
    4. Re-validate hierarchy_level from database (CRITICAL)
    5. Verify claimed level matches DB
    6. Return validated context

    Args:
        x_rbac_filters: Base64-encoded JSON with RBAC filters
                       Can be either:
                       - Just the data object: {"username": "...", "hierarchy_level": ...}
                       - Full response: {"status": "success", "data": {...}}
        db: Database session for validation

    Returns:
        Dict with VALIDATED RBAC filters (always from DB)

    Raises:
        HTTPException: If filters are missing, invalid, or user not found
    """
    if not x_rbac_filters:
        logger.warning("Missing X-RBAC-Filters header")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing RBAC filters. Please ensure you're authenticated."
        )

    try:
        # Step 1: Decode base64 → JSON (try multiple encodings)
        decoded_bytes = base64.b64decode(x_rbac_filters)

        # Try UTF-8 first (most common)
        try:
            filters_json = decoded_bytes.decode('utf-8')
        except UnicodeDecodeError as utf8_error:
            logger.warning(f"UTF-8 decode failed, trying latin-1: {utf8_error}")
            # Fallback to latin-1 (which accepts all bytes)
            try:
                filters_json = decoded_bytes.decode('latin-1')
            except UnicodeDecodeError:
                # Last resort: ignore errors
                logger.error("All encoding attempts failed, using utf-8 with ignore")
                filters_json = decoded_bytes.decode('utf-8', errors='ignore')

        filters = json.loads(filters_json)

        # Step 2: Check if full response was sent instead of just data
        if 'status' in filters and 'data' in filters:
            logger.warning(
                "Received full response object in X-RBAC-Filters. "
                "Extracting 'data' field. Please send only the data object."
            )
            filters = filters['data']

        # Step 3: Validate required fields
        username = filters.get('username')
        if not username:
            raise ValueError("Missing required field: username")

        logger.debug(f"Validating RBAC filters for username: {username}")

        # Step 4: CRITICAL - Re-validate from database
        result = await db.execute(
            select(Usuario, Sucursal)
            .outerjoin(Sucursal, Usuario.fk_sucursal == Sucursal.pk_sucursal)
            .where(Usuario.usuario == username)
        )
        row = result.first()

        if not row:
            logger.error(f"SECURITY: Usuario '{username}' not found in database")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Usuario '{username}' not found"
            )

        usuario, sucursal = row

        # Step 5: Calculate REAL hierarchy level from database
        rbac_config = get_rbac_config()
        role_ids = [usuario.fk_rol] if usuario.fk_rol else []
        verified_level = rbac_config.get_hierarchy_level(role_ids)
        verified_scope = rbac_config.get_data_scope(role_ids)
        verified_geo_scope = rbac_config.get_geographic_scope_level(role_ids)

        # Step 6: Security check - verify claimed level matches DB
        claimed_level = filters.get('hierarchy_level')
        if claimed_level and claimed_level != verified_level:
            logger.warning(
                f"SECURITY ALERT: Level mismatch for {username}. "
                f"Claimed: {claimed_level}, DB: {verified_level}. "
                f"Using DB value."
            )

        # Step 7: Return VALIDATED context (always use DB values)
        validated_filters = {
            'username': username,
            'user_pk': usuario.pk_usuario,
            'hierarchy_level': verified_level,  # Always from DB
            'data_scope': verified_scope,
            'geographic_scope': verified_geo_scope,
            'role_ids': role_ids,
            'sucursal_id': usuario.fk_sucursal,
            'distribuidor_id': sucursal.fk_distribuidor if sucursal else None,
        }

        logger.info(
            f"✅ RBAC filters validated: {username} → "
            f"level={verified_level}, scope={verified_scope}, "
            f"sucursal={usuario.fk_sucursal}"
        )

        return validated_filters

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to validate RBAC filters: {e}")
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

        # Use values from context if provided, otherwise will be loaded from DB
        self.user_pk: Optional[int] = rbac_context.get('user_pk')
        self.sucursal_id: Optional[int] = rbac_context.get('sucursal_id')
        self.distribuidor_id: Optional[int] = rbac_context.get('distribuidor_id')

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
        stmt = stmt.outerjoin(
            Usuario, Oferta.fk_usuario_creacion == Usuario.pk_usuario
        ).outerjoin(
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
        stmt = stmt.outerjoin(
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

        stmt = stmt.outerjoin(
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
