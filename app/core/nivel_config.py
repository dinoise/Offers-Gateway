"""
Geographic Level Configuration.

Maps nivel IDs to hierarchy levels for RBAC filtering.
Based on organizational structure from entidad/nivel tables.
"""

from typing import Optional
from app.core.logging import get_logger

logger = get_logger(__name__)


# Mapeo: fk_nivel → hierarchy_level
# Basado en análisis de la estructura organizacional de MaxiKash
NIVEL_TO_HIERARCHY_MAPPING = {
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
HIERARCHY_TO_NIVEL_NAME = {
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


def map_nivel_to_hierarchy(fk_nivel: Optional[int]) -> int:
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

    hierarchy_level = NIVEL_TO_HIERARCHY_MAPPING.get(fk_nivel, 9)

    if hierarchy_level == 9 and fk_nivel not in NIVEL_TO_HIERARCHY_MAPPING:
        logger.warning(
            f"Unmapped fk_nivel={fk_nivel}, returning default level 9. "
            "Consider adding to NIVEL_TO_HIERARCHY_MAPPING"
        )

    logger.debug(f"Mapped fk_nivel={fk_nivel} → hierarchy_level={hierarchy_level}")
    return hierarchy_level


def get_nivel_name_by_hierarchy(hierarchy_level: int) -> str:
    """
    Get nivel name by hierarchy level.

    Args:
        hierarchy_level: Hierarchy level (1-9)

    Returns:
        Nivel name or "Unknown"
    """
    return HIERARCHY_TO_NIVEL_NAME.get(hierarchy_level, "Unknown")


def combine_hierarchy_levels(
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
