"""
Application Configuration

Settings management using Pydantic Settings.

Environment Variables:
    All settings can be overridden with environment variables.
    Pydantic reads .env file automatically and is case-insensitive.

    Example .env:
        APP_NAME=My App
        DEBUG=true
        ENVIRONMENT=production
        LOG_LEVEL=WARNING
"""

from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    Reads from .env file automatically. Case-insensitive.
    Example: APP_NAME, app_name, or App_Name all map to app_name field.
    """

    # ==================== Model Configuration ====================
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,  # APP_NAME = app_name = App_Name
        env_ignore_empty=True,  # Ignore empty env vars, use defaults
        extra="allow",  # Allow extra env vars (for future use)
        validate_default=True,  # Validate default values
    )

    # ==================== Application ====================
    app_name: str = Field(
        default="MaxiKash APIFication",
        description="Application name displayed in docs and logs"
    )

    app_version: str = Field(
        default="0.1.0",
        description="Application version (semver)"
    )

    debug: bool = Field(
        default=False,
        description="Enable debug mode (verbose logging, auto-reload)"
    )

    environment: Literal["local", "development", "staging", "production"] = Field(
        default="development",
        description="Deployment environment"
    )

    # ==================== Google Cloud ====================
    google_cloud_project: str = Field(
        default="maxikash-ai-dev",
        description="Google Cloud Project ID"
    )

    google_cloud_location: str = Field(
        default="us-central1",
        description="Google Cloud Location"
    )

    # ==================== API ====================
    api_v1_prefix: str = Field(
        default="/api/v1",
        description="API v1 route prefix"
    )

    # ==================== Server ====================
    host: str = Field(
        default="0.0.0.0",
        description="Server bind host"
    )

    port: int = Field(
        default=8000,
        ge=1,
        le=65535,
        description="Server bind port"
    )

    # ==================== Logging ====================
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Logging level"
    )

    # ==================== Database (MySQL) ====================
    database_url: str | None = Field(
        default=None,
        description="Full database URL (mysql+aiomysql://user:pass@host:port/db)"
    )

    # Individual DB components (used if database_url not provided)
    mysql_user: str = Field(
        default="maxikash_user",
        description="MySQL username"
    )

    mysql_password: str = Field(
        default="changeme",
        description="MySQL password"
    )

    mysql_host: str = Field(
        default="localhost",
        description="MySQL host"
    )

    mysql_port: int = Field(
        default=3306,
        ge=1,
        le=65535,
        description="MySQL port"
    )

    mysql_database: str = Field(
        default="maxikash_apification",
        description="MySQL database name"
    )

    mysql_charset: str = Field(
        default="utf8mb4",
        description="MySQL character set"
    )

    # Connection Pool Settings (for Compute Engine - not serverless)
    db_pool_size: int = Field(
        default=5,
        ge=1,
        le=50,
        description="Database connection pool size"
    )

    db_max_overflow: int = Field(
        default=10,
        ge=0,
        le=50,
        description="Max connections beyond pool_size"
    )

    db_pool_timeout: int = Field(
        default=30,
        ge=1,
        le=120,
        description="Pool connection timeout (seconds)"
    )

    db_pool_recycle: int = Field(
        default=1800,
        ge=300,
        le=7200,
        description="Recycle connections after N seconds"
    )

    db_echo: bool = Field(
        default=False,
        description="Echo SQL queries (debug only)"
    )

    # ==================== Computed Properties ====================

    @property
    def db_url(self) -> str:
        """
        Computed database URL for async SQLAlchemy with MySQL.

        Uses database_url if provided, otherwise constructs from components.
        Automatically uses aiomysql driver for async support.
        """
        if self.database_url:
            return self.database_url

        return (
            f"mysql+aiomysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
            f"?charset={self.mysql_charset}"
        )

    @property
    def is_local(self) -> bool:
        """Check if running in local environment."""
        return self.environment.lower() == "local"

    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment.lower() == "development"

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment.lower() == "production"

    @property
    def effective_log_level(self) -> str:
        """Get effective log level based on environment."""
        if self.debug:
            return "DEBUG"

        # Use explicit log_level if set
        if self.log_level:
            return self.log_level.upper()

        # Auto-configure based on environment
        env_map = {
            "local": "DEBUG",
            "development": "DEBUG",
            "staging": "INFO",
            "production": "WARNING",
        }
        return env_map.get(self.environment.lower(), "INFO")


# Global settings instance
settings = Settings()
