"""
RBAC Configuration and Helpers.

Maps roles to hierarchy levels and provides utility functions
for role-based access control using Pydantic models.
"""

from typing import Dict, List, Optional

from app.core.logging import get_logger
from app.core.rbac_models import RBACSettings, get_rbac_settings

logger = get_logger(__name__)


class RBACConfig:
    """
    Role-Based Access Control configuration.

    Uses Pydantic Settings for type-safe configuration management.
    Replaces legacy agent_config.json approach.
    """

    def __init__(self, settings: Optional[RBACSettings] = None):
        """
        Initialize RBAC configuration.

        Args:
            settings: RBACSettings instance (uses singleton if not provided)
        """
        self.settings: RBACSettings = settings or get_rbac_settings()
        logger.debug("RBACConfig initialized with Pydantic Settings")

    def get_hierarchy_level(self, role_ids: List[int]) -> int:
        """
        Get the highest hierarchy level for a user's roles.

        Lower number = higher authority (1 = Director, 9 = Support)

        Args:
            role_ids: List of role IDs the user has

        Returns:
            Hierarchy level (1-9), defaults to 9 if no roles found
        """
        if not role_ids:
            logger.warning("No role_ids provided, defaulting to level 9")
            return 9  # Lowest privilege by default

        # Find the LOWEST level number (highest authority)
        min_level = 9
        for role_id in role_ids:
            role_str = str(role_id)
            if role_str in self.settings.role_details:
                role_detail = self.settings.role_details[role_str]
                level = role_detail.level
                min_level = min(min_level, level)
                logger.debug(
                    f"Role {role_id} ({role_detail.name}) maps to level {level}"
                )

        logger.info(f"Calculated hierarchy level {min_level} for role_ids {role_ids}")
        return min_level

    def get_data_scope(self, role_ids: List[int]) -> str:
        """
        Get data scope for user's roles.

        Args:
            role_ids: List of role IDs

        Returns:
            Data scope string (e.g., 'national', 'regional', 'personal_clients')
        """
        hierarchy_level: int = self.get_hierarchy_level(role_ids)

        # Use mapping from settings (centralized configuration)
        scope: str = self.settings.data_scope_mapping.level_to_scope.get(
            hierarchy_level,
            self.settings.data_scope_mapping.default_scope
        )

        logger.debug(f"Level {hierarchy_level} maps to scope '{scope}'")
        return scope

    def get_geographic_scope_level(self, role_ids: List[int]) -> str:
        """
        Get geographic scope level for filtering.

        Args:
            role_ids: List of role IDs

        Returns:
            Geographic scope ('national', 'divisional', 'regional', 'multi_branch', 'single_branch')
        """
        hierarchy_level = self.get_hierarchy_level(role_ids)

        # Use mapping from settings (centralized configuration)
        return self.settings.geographic_scope_mapping.get_scope_for_level(hierarchy_level)

    def can_access_resource(self, role_ids: List[int], resource_type: str) -> bool:
        """
        Check if user can access a specific resource type.

        Args:
            role_ids: List of role IDs
            resource_type: Type of resource (e.g., 'ofertas', 'personas', 'financial_data')

        Returns:
            True if user can access the resource
        """
        hierarchy_level: int = self.get_hierarchy_level(role_ids)

        # Use access matrix from settings (centralized configuration)
        allowed_levels: List[int] = self.settings.resource_access_matrix.get_allowed_levels(resource_type)
        can_access: bool = hierarchy_level in allowed_levels

        logger.debug(
            f"Level {hierarchy_level} {'CAN' if can_access else 'CANNOT'} "
            f"access '{resource_type}'"
        )
        return can_access

    def get_role_name(self, role_id: int) -> str:
        """
        Get role name from role ID.

        Args:
            role_id: Role ID

        Returns:
            Role name or 'Unknown'
        """
        role_str = str(role_id)

        if role_str in self.settings.role_details:
            return self.settings.role_details[role_str].name
        return "Unknown"

    # ==================== Geographic Level Methods ====================

    # Mapping from nivel.orden (1-6) to hierarchy_level (1-9)
    # nivel.orden: 1=ASESORIA (bajo), 6=DIRECCION (alto)
    # hierarchy_level: 1=Alta Dirección (alto), 9=Soporte (bajo)
    ORDEN_TO_HIERARCHY: Dict[int, int] = {
        6: 1,  # DIRECCION → Alta Dirección
        5: 2,  # GERENCIA NACIONAL → Gerencia Nacional
        4: 3,  # DIVISION → Gestión Divisional
        3: 4,  # REGION → Gestión Regional
        2: 5,  # SUPERVISION → Supervisión
        1: 8,  # ASESORIA → Operaciones Front-End
    }

    def convert_orden_to_hierarchy(self, orden: Optional[int]) -> int:
        """
        Convert nivel.orden to hierarchy_level dynamically.

        This replaces hardcoded nivel_to_hierarchy mapping by using
        the 'orden' column from the nivel table directly.

        Production nivel table (niveles_prod.csv):
            orden=6 → DIRECCION    → hierarchy_level=1 (Alta Dirección)
            orden=5 → GERENCIA NAC → hierarchy_level=2 (Gerencia Nacional)
            orden=4 → DIVISION     → hierarchy_level=3 (Gestión Divisional)
            orden=3 → REGION       → hierarchy_level=4 (Gestión Regional)
            orden=2 → SUPERVISION  → hierarchy_level=5 (Supervisión)
            orden=1 → ASESORIA     → hierarchy_level=8 (Operaciones Front-End)

        Args:
            orden: The 'orden' value from nivel table (1-6 in prod)

        Returns:
            Hierarchy level (1-9), defaults to 9 if orden is None or unmapped
        """
        default = self.settings.nivel_geografico_mapping.default_level

        if orden is None:
            logger.warning(f"nivel.orden is None, returning default level {default}")
            return default

        hierarchy_level = self.ORDEN_TO_HIERARCHY.get(orden, default)

        if hierarchy_level == default and orden not in self.ORDEN_TO_HIERARCHY:
            logger.warning(
                f"Unmapped nivel.orden={orden}, returning default level {default}. "
                f"Add mapping to ORDEN_TO_HIERARCHY if this is a new nivel."
            )

        logger.debug(f"Converted nivel.orden={orden} → hierarchy_level={hierarchy_level}")
        return hierarchy_level

    def map_nivel_to_hierarchy(
        self,
        fk_nivel: Optional[int],
        orden: Optional[int] = None
    ) -> int:
        """
        Map nivel geográfico to hierarchy level.

        HYBRID APPROACH:
        1. If 'orden' is provided (from DB), use dynamic conversion
        2. Otherwise, fall back to hardcoded fk_nivel mapping (legacy)

        Args:
            fk_nivel: Foreign key to nivel table (geographic level ID)
            orden: The 'orden' value from nivel table (preferred, dynamic)

        Returns:
            Hierarchy level (1-9), defaults to configured default_level if not found
        """
        default = self.settings.nivel_geografico_mapping.default_level

        # PREFERRED: Use orden if available (dynamic from DB)
        if orden is not None:
            return self.convert_orden_to_hierarchy(orden)

        # FALLBACK: Use hardcoded fk_nivel mapping (legacy)
        if fk_nivel is None:
            logger.warning(f"Both fk_nivel and orden are None, returning default level {default}")
            return default

        # Use mapping from settings (centralized configuration)
        mapping = self.settings.nivel_geografico_mapping.nivel_to_hierarchy
        hierarchy_level = mapping.get(fk_nivel, default)

        if hierarchy_level == default and fk_nivel not in mapping:
            logger.warning(
                f"Unmapped fk_nivel={fk_nivel} (no orden provided), returning default level {default}. "
                "Consider passing nivel.orden for dynamic mapping."
            )

        logger.debug(f"Mapped fk_nivel={fk_nivel} → hierarchy_level={hierarchy_level} (legacy)")
        return hierarchy_level

    def get_nivel_name_by_hierarchy(self, hierarchy_level: int) -> str:
        """
        Get nivel name by hierarchy level.

        Args:
            hierarchy_level: Hierarchy level (1-9)

        Returns:
            Nivel name or "Unknown"
        """
        return self.settings.nivel_geografico_mapping.hierarchy_to_name.get(
            hierarchy_level,
            "Unknown"
        )

    def combine_hierarchy_levels(
        self,
        role_level: int,
        geographic_level: Optional[int],
        strategy: str = "priority_geographic"
    ) -> tuple[int, str]:
        """
        Combine role-based and geographic-based hierarchy levels.

        Args:
            role_level: Hierarchy level from user's role
            geographic_level: Hierarchy level from user's geographic assignment (usuario_nivel)
            strategy: Combination strategy:
                - 'priority_geographic': Use geographic if available, else role
                - 'most_permissive': Use lowest number (highest access)
                - 'most_restrictive': Use highest number (lowest access)

        Returns:
            (final_level, source) where source is 'role', 'geographic', or 'combined'
        """
        if geographic_level is None or geographic_level == self.settings.nivel_geografico_mapping.default_level:
            # No geographic assignment, use role
            logger.debug(f"No geographic assignment, using role level {role_level}")
            return (role_level, "role")

        if strategy == "priority_geographic":
            # Use geographic level if it exists
            logger.info(
                f"Using geographic level {geographic_level} (role was {role_level})"
            )
            return (geographic_level, "geographic")

        if strategy == "most_permissive":
            # Use lowest number (highest access)
            final_level = min(role_level, geographic_level)
            source = "geographic" if final_level == geographic_level else "role"
            logger.info(
                f"Using most permissive: {final_level} "
                f"(role={role_level}, geo={geographic_level})"
            )
            return (final_level, source)

        if strategy == "most_restrictive":
            # Use highest number (lowest access)
            final_level = max(role_level, geographic_level)
            source = "geographic" if final_level == geographic_level else "role"
            logger.info(
                f"Using most restrictive: {final_level} "
                f"(role={role_level}, geo={geographic_level})"
            )
            return (final_level, source)

        logger.warning(f"Unknown strategy '{strategy}', using priority_geographic")
        return (geographic_level, "geographic")


# Global instance for backwards compatibility
# This allows existing code to work without changes
_rbac_config_instance: Optional[RBACConfig] = None


def get_rbac_config() -> RBACConfig:
    """
    Get global RBACConfig instance (singleton pattern).

    Returns:
        Shared RBACConfig instance
    """
    global _rbac_config_instance
    if _rbac_config_instance is None:
        _rbac_config_instance = RBACConfig()
    return _rbac_config_instance


# Backward compatibility functions that delegate to singleton
def load_agent_config() -> dict:
    """
    Load agent configuration (backward compatibility wrapper).

    Returns dict representation of RBACSettings for legacy code.
    DEPRECATED: Use get_rbac_settings() instead.
    """
    settings = get_rbac_settings()
    # Convert Pydantic models to dict for backward compatibility
    return {
        "role_hierarchy_config": {
            "version": settings.version,
            "description": settings.description,
            "role_details": {
                k: v.model_dump() for k, v in settings.role_details.items()
            },
            "hierarchy_levels": {
                k: v.model_dump() for k, v in settings.hierarchy_levels.items()
            },
            "ai_capabilities_by_level": {
                k: v.model_dump() for k, v in settings.ai_capabilities_by_level.items()
            },
            "data_filtering_rules": settings.data_filtering_rules.model_dump(),
            "query_restrictions": {
                k: v.model_dump() for k, v in settings.query_restrictions.items()
            },
            "escalation_matrix": {
                k: v.model_dump() for k, v in settings.escalation_matrix.items()
            },
        }
    }


def get_hierarchy_level(role_ids: List[int]) -> int:
    """Get hierarchy level (backward compatibility wrapper)."""
    return get_rbac_config().get_hierarchy_level(role_ids)


def get_data_scope(role_ids: List[int]) -> str:
    """Get data scope (backward compatibility wrapper)."""
    return get_rbac_config().get_data_scope(role_ids)


def get_geographic_scope_level(role_ids: List[int]) -> str:
    """Get geographic scope level (backward compatibility wrapper)."""
    return get_rbac_config().get_geographic_scope_level(role_ids)


def can_access_resource(role_ids: List[int], resource_type: str) -> bool:
    """Check resource access (backward compatibility wrapper)."""
    return get_rbac_config().can_access_resource(role_ids, resource_type)


def get_role_name(role_id: int) -> str:
    """Get role name (backward compatibility wrapper)."""
    return get_rbac_config().get_role_name(role_id)


# ==================== Geographic Level Backward Compatibility ====================
# These functions maintain compatibility with code that imported from nivel_config.py

def map_nivel_to_hierarchy(fk_nivel: Optional[int], orden: Optional[int] = None) -> int:
    """
    Map nivel geográfico ID to hierarchy level (backward compatibility wrapper).

    DEPRECATED: Import from rbac_config instead of nivel_config.
    """
    return get_rbac_config().map_nivel_to_hierarchy(fk_nivel, orden)


def get_nivel_name_by_hierarchy(hierarchy_level: int) -> str:
    """
    Get nivel name by hierarchy level (backward compatibility wrapper).

    DEPRECATED: Import from rbac_config instead of nivel_config.
    """
    return get_rbac_config().get_nivel_name_by_hierarchy(hierarchy_level)


def combine_hierarchy_levels(
    role_level: int,
    geographic_level: Optional[int],
    strategy: str = "priority_geographic"
) -> tuple[int, str]:
    """
    Combine hierarchy levels (backward compatibility wrapper).

    DEPRECATED: Import from rbac_config instead of nivel_config.
    """
    return get_rbac_config().combine_hierarchy_levels(
        role_level, geographic_level, strategy
    )


# Alias for backward compatibility with nivel_config.py
NivelConfig = RBACConfig
get_nivel_config = get_rbac_config
