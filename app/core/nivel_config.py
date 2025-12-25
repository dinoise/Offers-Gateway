"""
Geographic Level Configuration.

Maps nivel IDs to hierarchy levels for RBAC filtering.
Based on organizational structure from entidad/nivel tables.
"""

from typing import Optional, Dict
from app.core.logging import get_logger

logger = get_logger(__name__)


class NivelConfig:
    """
    Geographic level configuration for RBAC.

    Provides mapping between nivel IDs and hierarchy levels,
    and strategies for combining role-based and geographic-based levels.
    """

    def __init__(self):
        """Initialize configuration with default mappings."""
        # Mapeo: fk_nivel → hierarchy_level
        # Basado en análisis de la estructura organizacional de MaxiKash
        self.nivel_to_hierarchy: Dict[int, int] = {
            # Alta Dirección (nivel 1)
            6: 1,   # DIRECCIÓN
            18: 1,  # SUPERUSUARIO

            # Gerencia Nacional (nivel 2)
            19: 2,  # GERENCIA NACIONAL

            # Divisional (nivel 3)
            7: 3,   # DIVISIÓN
            4: 3,   # DIVISIÓN (legacy)

            # Regional (nivel 4)
            9: 4,   # REGIÓN
            1: 4,   # REGIONAL (legacy)

            # Supervisión (nivel 5)
            11: 5,  # SUPERVISIÓN
            2: 5,   # SUPERVISIÓN (legacy)

            # Operativo/Coordinación (nivel 6)
            3: 6,   # COORDINACIÓN
            5: 6,   # COORDINADOR

            # Asesoría/Promotor (nivel 8)
            17: 8,  # ASESORÍA
        }

        # Mapeo inverso para debugging
        self.hierarchy_to_nivel_name: Dict[int, str] = {
            1: "DIRECCIÓN / SUPERUSUARIO",
            2: "GERENCIA NACIONAL",
            3: "DIVISIÓN",
            4: "REGIÓN",
            5: "SUPERVISIÓN",
            6: "COORDINACIÓN",
            7: "ANÁLISIS ESPECIALIZADO",
            8: "ASESORÍA / OPERACIONES",
            9: "SOPORTE (sin asignación)",
        }

        logger.debug("NivelConfig initialized with default mappings")

    def map_nivel_to_hierarchy(self, fk_nivel: Optional[int]) -> int:
        """
        Map nivel ID to hierarchy level.

        Args:
            fk_nivel: Foreign key to nivel table

        Returns:
            Hierarchy level (1-9), defaults to 9 if not found
        """
        if fk_nivel is None:
            logger.warning("fk_nivel is None, returning default level 9")
            return 9

        hierarchy_level = self.nivel_to_hierarchy.get(fk_nivel, 9)

        if hierarchy_level == 9 and fk_nivel not in self.nivel_to_hierarchy:
            logger.warning(
                f"Unmapped fk_nivel={fk_nivel}, returning default level 9. "
                "Consider adding to nivel_to_hierarchy mapping"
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
        return self.hierarchy_to_nivel_name.get(hierarchy_level, "Unknown")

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
