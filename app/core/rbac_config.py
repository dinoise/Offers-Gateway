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
        self.settings = settings or get_rbac_settings()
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
        hierarchy_level = self.get_hierarchy_level(role_ids)

        # Map hierarchy level to data scope
        scope_mapping = {
            1: "national",           # Alta Dirección
            2: "national_by_area",   # Gerencia Nacional
            3: "multi_regional",     # Divisional
            4: "single_region",      # Regional
            5: "multi_branch",       # Supervisión
            6: "operational",        # Admin Operativa
            7: "functional_area",    # Análisis
            8: "personal_clients",   # Operaciones Front-End
            9: "limited_functional", # Soporte
        }

        scope = scope_mapping.get(hierarchy_level, "personal_clients")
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

        if hierarchy_level in [1, 2]:
            return "national"
        elif hierarchy_level == 3:
            return "divisional"
        elif hierarchy_level == 4:
            return "regional"
        elif hierarchy_level in [5, 6]:
            return "multi_branch"
        else:
            return "single_branch"

    def can_access_resource(self, role_ids: List[int], resource_type: str) -> bool:
        """
        Check if user can access a specific resource type.

        Args:
            role_ids: List of role IDs
            resource_type: Type of resource (e.g., 'ofertas', 'personas', 'financial_data')

        Returns:
            True if user can access the resource
        """
        hierarchy_level = self.get_hierarchy_level(role_ids)

        # Resource access matrix
        access_matrix = {
            'ofertas': [1, 2, 3, 4, 5, 6, 7, 8],          # All except support
            'personas': [1, 2, 3, 4, 5, 6, 7, 8],         # All except support
            'financial_data': [1, 2, 3],                  # Only strategic levels
            'sensitive_metrics': [1, 2, 3, 4, 5],         # Up to supervisory
            'analytical_tools': [1, 2, 3, 4, 5, 6, 7],    # Not for operations
        }

        allowed_levels = access_matrix.get(resource_type, [1, 2, 3, 4, 5, 6, 7, 8, 9])
        can_access = hierarchy_level in allowed_levels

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
