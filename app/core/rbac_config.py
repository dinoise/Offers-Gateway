"""
RBAC Configuration and Helpers.

Maps roles to hierarchy levels and provides utility functions
for role-based access control based on agent_config.json.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional
from functools import lru_cache

from app.core.logging import get_logger

logger = get_logger(__name__)


class RBACConfig:
    """
    Role-Based Access Control configuration.

    Loads role hierarchy from agent_config.json and provides
    methods for hierarchy level calculation and access control.
    """

    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize RBAC configuration.

        Args:
            config_path: Path to agent_config.json, defaults to app/core/agent_config.json
        """
        self.config_path = config_path or Path(__file__).parent / "agent_config.json"
        self._config: Optional[dict] = None
        logger.debug(f"RBACConfig initialized with config_path={self.config_path}")

    @property
    def config(self) -> dict:
        """
        Lazy-load configuration from file.

        Returns:
            Configuration dictionary
        """
        if self._config is None:
            self._config = self._load_config()
        return self._config

    def _load_config(self) -> dict:
        """
        Load agent configuration with role hierarchy.

        Returns:
            Dict with role hierarchy configuration
        """
        if not self.config_path.exists():
            logger.warning(
                f"Agent config not found at {self.config_path}, using default config"
            )
            return self._get_default_config()

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                logger.info("Agent config loaded successfully")
                return config
        except Exception as e:
            logger.error(f"Error loading agent config: {e}")
            return self._get_default_config()

    def _get_default_config(self) -> dict:
        """Default role configuration if file not found."""
        return {
            "role_hierarchy_config": {
                "role_details": {
                    "10": {"name": "ADMINISTRADOR", "level": 1},
                    "32": {"name": "DIRECTOR", "level": 1},
                    "8": {"name": "GERENTE MESA CONTROL", "level": 2},
                    "4": {"name": "PROMOTOR", "level": 8},
                }
            }
        }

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

        role_details = self.config.get("role_hierarchy_config", {}).get("role_details", {})

        # Find the LOWEST level number (highest authority)
        min_level = 9
        for role_id in role_ids:
            role_str = str(role_id)
            if role_str in role_details:
                level = role_details[role_str].get("level", 9)
                min_level = min(min_level, level)
                logger.debug(
                    f"Role {role_id} ({role_details[role_str].get('name')}) "
                    f"maps to level {level}"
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
        role_details = self.config.get("role_hierarchy_config", {}).get("role_details", {})
        role_str = str(role_id)

        if role_str in role_details:
            return role_details[role_str].get("name", "Unknown")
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
    """Load agent configuration (backward compatibility wrapper)."""
    return get_rbac_config().config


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
