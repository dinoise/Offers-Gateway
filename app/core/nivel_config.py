"""
Geographic Level Configuration.

Maps nivel IDs to hierarchy levels for RBAC filtering.
Based on organizational structure from entidad/nivel tables.

Configuration is now centralized in rbac_models.py.
"""

from typing import Dict, Optional

from app.core.logging import get_logger
from app.core.rbac_models import RBACSettings, get_rbac_settings

logger = get_logger(__name__)


class NivelConfig:
    """
    Geographic level configuration for RBAC.

    Provides mapping between nivel IDs and hierarchy levels,
    and strategies for combining role-based and geographic-based levels.

    Configuration is loaded from RBACSettings (rbac_models.py).
    """

    def __init__(self, settings: Optional[RBACSettings] = None):
        """
        Initialize configuration with settings.

        Args:
            settings: RBACSettings instance (uses singleton if not provided)
        """
        self.settings = settings or get_rbac_settings()
        logger.debug("NivelConfig initialized using RBACSettings")

    def map_nivel_to_hierarchy(self, fk_nivel: Optional[int]) -> int:
        """
        Map nivel ID to hierarchy level.

        Args:
            fk_nivel: Foreign key to nivel table

        Returns:
            Hierarchy level (1-9), defaults to configured default_level if not found
        """
        default: int = self.settings.nivel_geografico_mapping.default_level
        if fk_nivel is None:
            logger.warning(f"fk_nivel is None, returning default level {default}")
            return default

        # Use mapping from settings (centralized configuration)
        mapping: Dict[int, int] = self.settings.nivel_geografico_mapping.nivel_to_hierarchy
        hierarchy_level: int = mapping.get(fk_nivel, default)

        if hierarchy_level == default and fk_nivel not in mapping:
            logger.warning(
                f"Unmapped fk_nivel={fk_nivel}, returning default level {default}. "
                "Consider adding to RBAC_NIVEL_GEOGRAFICO_MAPPING__NIVEL_TO_HIERARCHY"
            )

        logger.debug(f"Mapped fk_nivel={fk_nivel} → hierarchy_level={hierarchy_level}")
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
        if geographic_level is None or geographic_level == 9:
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
_nivel_config_instance: Optional[NivelConfig] = None


def get_nivel_config() -> NivelConfig:
    """
    Get global NivelConfig instance (singleton pattern).

    Returns:
        Shared NivelConfig instance
    """
    global _nivel_config_instance
    if _nivel_config_instance is None:
        _nivel_config_instance = NivelConfig()
    return _nivel_config_instance


# Backward compatibility functions that delegate to singleton
def map_nivel_to_hierarchy(fk_nivel: Optional[int]) -> int:
    """Map nivel ID to hierarchy level (backward compatibility wrapper)."""
    return get_nivel_config().map_nivel_to_hierarchy(fk_nivel)


def get_nivel_name_by_hierarchy(hierarchy_level: int) -> str:
    """Get nivel name by hierarchy level (backward compatibility wrapper)."""
    return get_nivel_config().get_nivel_name_by_hierarchy(hierarchy_level)


def combine_hierarchy_levels(
    role_level: int,
    geographic_level: Optional[int],
    strategy: str = "priority_geographic"
) -> tuple[int, str]:
    """Combine hierarchy levels (backward compatibility wrapper)."""
    return get_nivel_config().combine_hierarchy_levels(
        role_level, geographic_level, strategy
    )
