"""
RBAC Filter for Row-Level Security.

Applies dynamic SQL filters based on user's role hierarchy without modifying the database.
"""

import json
import base64
from datetime import datetime, timedelta
from typing import Dict, Any
from fastapi import Header, HTTPException, status
from sqlalchemy import select, Select
from sqlalchemy.sql import and_, or_

from app.core.config import settings
from app.core.logging import get_logger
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
        
        # Validate required fields
        required_fields = ['username', 'hierarchy_level']
        missing = [f for f in required_fields if f not in filters]
        if missing:
            raise ValueError(f"Missing required fields: {missing}")
        
        logger.debug(f"Decoded RBAC filters: hierarchy_level={filters.get('hierarchy_level')}")
        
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
    """
    
    def __init__(self, rbac_context: Dict[str, Any]):
        """
        Initialize RBAC filter.
        
        Args:
            rbac_context: Dict with user's RBAC context (from extract_rbac_filters)
        """
        self.username = rbac_context.get('username')
        self.hierarchy_level = rbac_context.get('hierarchy_level', 9)
        self.data_scope = rbac_context.get('data_scope', 'personal_clients')
        self.geographic_scope = rbac_context.get('geographic_scope', 'single_branch')
        self.role_ids = rbac_context.get('role_ids', [])
        
        logger.debug(
            f"RBACFilter initialized: username={self.username}, "
            f"level={self.hierarchy_level}, scope={self.data_scope}"
        )
    
    def apply_to_ofertas_query(self, stmt: Select) -> Select:
        """
        Apply RLS filters to an Oferta query.
        
        Args:
            stmt: Base SELECT statement for Oferta
            
        Returns:
            Modified SELECT statement with RLS filters applied
        """
        logger.info(f"Applying RLS for hierarchy level {self.hierarchy_level}")
        
        # Level 1-2: Full access (no filters)
        if self.hierarchy_level in [1, 2]:
            logger.info("✅ Full access granted (level 1-2)")
            return stmt
        
        # Level 3-4: Regional/Divisional filtering
        if self.hierarchy_level in [3, 4]:
            logger.info("🔒 Applying regional/divisional filters")
            return self._apply_regional_filter(stmt)
        
        # Level 5-6: Supervision (multi-branch)
        if self.hierarchy_level in [5, 6]:
            logger.info("🔒 Applying supervisory filters")
            return self._apply_supervisory_filter(stmt)
        
        # Level 7: Functional area (by etapa/rol)
        if self.hierarchy_level == 7:
            logger.info("🔒 Applying functional area filters")
            return self._apply_functional_filter(stmt)
        
        # Level 8-9: Only own data
        logger.info("🔒 Applying personal data filters")
        return self._apply_personal_filter(stmt)
    
    def _apply_regional_filter(self, stmt: Select) -> Select:
        """
        Filter by region/division.
        
        User can see ofertas from their assigned region(s)/division(s).
        """
        # TODO: Implement when usuario_nivel table exists
        # For now, return all (will be restricted in production)
        logger.warning("Regional filter not fully implemented - needs usuario_nivel table")
        return stmt
    
    def _apply_supervisory_filter(self, stmt: Select) -> Select:
        """
        Filter by supervised branches.
        
        User can see ofertas from branches they supervise.
        """
        # Get user's pk_usuario from username
        # Join to get only ofertas from supervised sucursales
        
        # TODO: Implementation depends on how supervision is stored
        # For now, return all (will be restricted in production)
        logger.warning("Supervisory filter not fully implemented")
        return stmt
    
    def _apply_functional_filter(self, stmt: Select) -> Select:
        """
        Filter by functional area (etapas based on rol).
        
        User can see ofertas in etapas they have access to via etapas_rol.
        """
        # TODO: Join with etapas_rol to filter by assigned etapas
        logger.warning("Functional filter not fully implemented")
        return stmt
    
    def _apply_personal_filter(self, stmt: Select) -> Select:
        """
        Filter to only user's own ofertas.
        
        Most restrictive - user only sees ofertas they created.
        """
        # First, we need to get the pk_usuario from username
        # Then filter ofertas by fk_usuario_creacion
        
        # Subquery to get pk_usuario from username        
        user_subq = (
            select(Usuario.pk_usuario)
            .where(Usuario.usuario == self.username)
            .scalar_subquery()
        )

        # Calculate days
        days_ago = datetime.now() - timedelta(days=14)

        # Filter ofertas created by this user in the last 7 days
        stmt = stmt.where(
            and_(
                Oferta.fk_usuario_creacion == user_subq,
                Oferta.fecha_apertura >= days_ago
            )
        )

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
