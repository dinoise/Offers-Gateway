"""
Secret Management

Handles loading secrets from Google Cloud Secret Manager.
All database connection credentials are stored as secrets.

Usage:
    from app.core.secrets import get_secrets

    secrets = get_secrets()
    db_user = secrets.mysql_user
    db_password = secrets.mysql_password
"""

import os
from functools import lru_cache
from typing import Optional
from datetime import datetime

from google.cloud import secretmanager
from google.api_core import exceptions as gcp_exceptions
from app.core.config import settings

from app.core.logging import get_logger

logger = get_logger(__name__)


# ==================== Secret Name Constants ====================
# Centralized secret names for easy maintenance

class SecretNames:
    """
    Constants for secret names in Google Cloud Secret Manager.

    Nomenclature: <cliente>-<servicio>-<ambiente>-<proposito>
    - All lowercase
    - Hyphens as separators
    - Format: maxikash-apification-{env}-{purpose}

    Note: Environment is determined at runtime from ENVIRONMENT variable
    """

    # Environment prefixes (determined at runtime)
    @staticmethod
    def _get_prefix() -> str:
        """Get secret name prefix based on environment."""
        import os
        env = os.getenv("ENVIRONMENT", "dev").lower()
        # Map environment names
        env_map = {
            "local": "dev",
            "development": "dev",
            "staging": "staging",
            "production": "prod",
            "prod": "prod"
        }
        env = env_map.get(env, env)
        return f"maxikash-apification-{env}"

    # Database credentials (ALL REQUIRED)
    # Format: maxikash-apification-{env}-mysql-{field}
    @classmethod
    def get_mysql_user(cls) -> str:
        """Get MySQL user secret name for current environment."""
        return f"{cls._get_prefix()}-mysql-user"

    @classmethod
    def get_mysql_password(cls) -> str:
        """Get MySQL password secret name for current environment."""
        return f"{cls._get_prefix()}-mysql-password"

    @classmethod
    def get_mysql_host(cls) -> str:
        """Get MySQL host secret name for current environment."""
        return f"{cls._get_prefix()}-mysql-host"

    @classmethod
    def get_mysql_port(cls) -> str:
        """Get MySQL port secret name for current environment."""
        return f"{cls._get_prefix()}-mysql-port"

    @classmethod
    def get_mysql_database(cls) -> str:
        """Get MySQL database secret name for current environment."""
        return f"{cls._get_prefix()}-mysql-database"

    @classmethod
    def get_mysql_charset(cls) -> str:
        """Get MySQL charset secret name for current environment."""
        return f"{cls._get_prefix()}-mysql-charset"

    # Future secrets can be added here with same pattern
    # @classmethod
    # def get_api_key(cls) -> str:
    #     return f"{cls._get_prefix()}-api-key"


# ==================== Secret Manager ====================

class SecretManager:
    """
    Manages secrets from Google Cloud Secret Manager.

    ALWAYS uses Secret Manager API - no fallback to .env for secrets.
    Caches secrets for 1 hour to reduce API calls.

    Example:
        secret_manager = SecretManager(project_id="maxikash-ai-dev")
        password = secret_manager.get_secret(SecretNames.MYSQL_PASSWORD)
    """

    def __init__(
        self,
        project_id: str,
        cache_ttl_seconds: int = 3600  # 1 hour
    ):
        """
        Initialize Secret Manager.

        Args:
            project_id: Google Cloud Project ID (REQUIRED)
            cache_ttl_seconds: How long to cache secrets (default: 1 hour)
        """
        if not project_id:
            raise ValueError("project_id is required for Secret Manager")

        self.project_id = project_id
        self.cache_ttl_seconds = cache_ttl_seconds

        # Cache for secrets
        self._cache = {}
        self._cache_times = {}

        # Initialize Secret Manager client
        try:
            self._client = secretmanager.SecretManagerServiceClient()
            logger.info(f"🔐 Secret Manager initialized for project: {project_id}")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Secret Manager client: {e}")
            raise

    def get_secret(
        self,
        secret_name: str,
        version: str = "latest"
    ) -> str:
        """
        Retrieve a secret from Google Cloud Secret Manager.

        Priority order:
        1. Check cache (if not expired)
        2. Fetch from Secret Manager API

        Args:
            secret_name: Name of the secret (use SecretNames constants)
            version: Secret version to retrieve (default: "latest")

        Returns:
            str: Secret value

        Raises:
            ValueError: If secret not found or permission denied

        Example:
            password = secret_manager.get_secret(SecretNames.MYSQL_PASSWORD)
        """
        # 1. Check cache (if not expired)
        cached_value = self._get_from_cache(secret_name)
        if cached_value is not None:
            logger.debug(f"🔑 Secret '{secret_name}' retrieved from cache")
            return cached_value

        # 2. Fetch from Secret Manager API
        try:
            secret_value = self._fetch_from_secret_manager(secret_name, version)
            self._set_cache(secret_name, secret_value)
            logger.info(f"🔑 Secret '{secret_name}' retrieved from Secret Manager")
            return secret_value

        except ValueError as e:
            # Re-raise ValueError with context
            logger.error(f"❌ Failed to retrieve secret '{secret_name}': {e}")
            raise

        except Exception as e:
            # Unexpected error
            logger.error(f"❌ Unexpected error retrieving secret '{secret_name}': {e}")
            raise ValueError(f"Failed to retrieve secret '{secret_name}': {e}")

    def _get_from_cache(self, secret_name: str) -> Optional[str]:
        """Get secret from cache if not expired."""
        if secret_name not in self._cache:
            return None

        # Check if expired
        cache_time = self._cache_times.get(secret_name)
        if cache_time is None:
            return None

        age_seconds = (datetime.now() - cache_time).total_seconds()
        if age_seconds >= self.cache_ttl_seconds:
            # Expired - remove from cache
            del self._cache[secret_name]
            del self._cache_times[secret_name]
            logger.debug(f"🔄 Secret '{secret_name}' cache expired")
            return None

        return self._cache[secret_name]

    def _set_cache(self, secret_name: str, value: str) -> None:
        """Store secret in cache with timestamp."""
        self._cache[secret_name] = value
        self._cache_times[secret_name] = datetime.now()

    def _fetch_from_secret_manager(self, secret_name: str, version: str = "latest") -> str:
        """
        Fetch secret from Google Cloud Secret Manager.

        Raises:
            ValueError: If secret not found, permission denied, or timeout
        """
        # Build secret path
        secret_path = f"projects/{self.project_id}/secrets/{secret_name}/versions/{version}"

        try:
            response = self._client.access_secret_version(request={"name": secret_path})
            return response.payload.data.decode('UTF-8')

        except gcp_exceptions.NotFound:
            raise ValueError(
                f"Secret '{secret_name}' not found in Secret Manager. "
                f"Create it with: echo -n 'value' | gcloud secrets create {secret_name} --data-file=-"
            )

        except gcp_exceptions.PermissionDenied:
            raise ValueError(
                f"Permission denied accessing secret '{secret_name}'. "
                f"Grant access with: gcloud secrets add-iam-policy-binding {secret_name} "
                f"--member='serviceAccount:YOUR-SA@{self.project_id}.iam.gserviceaccount.com' "
                f"--role='roles/secretmanager.secretAccessor'"
            )

        except gcp_exceptions.DeadlineExceeded:
            raise ValueError(f"Timeout accessing secret '{secret_name}'")

        except Exception as e:
            raise ValueError(f"Error accessing secret '{secret_name}': {e}")

    def clear_cache(self) -> None:
        """Clear all cached secrets (useful for testing)."""
        self._cache.clear()
        self._cache_times.clear()
        logger.info("🔄 Secret cache cleared")

    # ==================== Secret Properties ====================
    # Direct access to secrets as properties (encapsulates logic)

    @property
    def mysql_user(self) -> str:
        """MySQL username from Secret Manager."""
        return self.get_secret(SecretNames.get_mysql_user())

    @property
    def mysql_password(self) -> str:
        """MySQL password from Secret Manager."""
        return self.get_secret(SecretNames.get_mysql_password())

    @property
    def mysql_host(self) -> str:
        """MySQL host from Secret Manager."""
        return self.get_secret(SecretNames.get_mysql_host())

    @property
    def mysql_port(self) -> int:
        """MySQL port from Secret Manager (converted to int)."""
        port_str = self.get_secret(SecretNames.get_mysql_port())
        try:
            return int(port_str)
        except ValueError:
            secret_name = SecretNames.get_mysql_port()
            raise ValueError(f"Secret '{secret_name}' value '{port_str}' is not a valid integer")

    @property
    def mysql_database(self) -> str:
        """MySQL database name from Secret Manager."""
        return self.get_secret(SecretNames.get_mysql_database())

    @property
    def mysql_charset(self) -> str:
        """MySQL charset from Secret Manager."""
        return self.get_secret(SecretNames.get_mysql_charset())


# ==================== Singleton Instance ====================

@lru_cache()
def get_secrets() -> SecretManager:
    """
    Get singleton SecretManager instance.

    Automatically detects project ID from environment.
    ALWAYS uses Secret Manager API (no .env fallback for secrets).

    Returns:
        SecretManager: Configured secret manager instance

    Raises:
        ValueError: If GOOGLE_CLOUD_PROJECT or GCP_PROJECT_ID not set

    Example:
        from app.core.secrets import get_secrets

        secrets = get_secrets()
        db_user = secrets.mysql_user
        db_password = secrets.mysql_password
    """
    # Get project ID from environment
    project_id = settings.google_cloud_project or os.getenv("GCP_PROJECT_ID")

    if not project_id:
        raise ValueError(
            "GOOGLE_CLOUD_PROJECT or GCP_PROJECT_ID environment variable required. "
            "Set it in .env or Cloud Run configuration."
        )

    return SecretManager(
        project_id=project_id,
        cache_ttl_seconds=3600  # 1 hour cache
    )
