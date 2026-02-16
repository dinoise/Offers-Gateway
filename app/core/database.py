"""
Database Configuration

SQLAlchemy async engine and session management for MySQL.

Usage:
    from app.core.database import get_db

    async def get_users(db: AsyncSession = Depends(get_db)):
        result = await db.execute(select(User))
        return result.scalars().all()
"""

import os
from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import AsyncAdaptedQueuePool, NullPool

from app.core.config import settings
from app.core.logging import get_logger
from app.core.secrets import get_secrets

logger = get_logger(__name__)

# ==================== Database URL Construction ====================
# Database credentials are ALWAYS loaded from Google Cloud Secret Manager
# No fallback to .env for secrets (only GOOGLE_CLOUD_PROJECT in .env)

try:
    # Get secrets instance
    secrets = get_secrets()

    # Get ALL database connection parameters from Secret Manager (via properties)
    mysql_user = secrets.mysql_user
    mysql_password = secrets.mysql_password
    mysql_host = secrets.mysql_host
    mysql_port = secrets.mysql_port  # Already converted to int
    mysql_database = secrets.mysql_database
    mysql_charset = secrets.mysql_charset

    # Construct database URL
    db_url = (
        f"mysql+aiomysql://{mysql_user}:{mysql_password}"
        f"@{mysql_host}:{mysql_port}/{mysql_database}"
        f"?charset={mysql_charset}"
    )

    logger.info(
        f"📊 Database URL constructed: "
        f"mysql+aiomysql://{mysql_user}:***@{mysql_host}:{mysql_port}/{mysql_database}"
    )
    logger.info(
        f"📊 Pool config: size={settings.db_pool_size}, max_overflow={settings.db_max_overflow}"
    )

except ValueError as e:
    import os

    env = os.getenv("ENVIRONMENT", "dev").lower()
    env_map = {
        "local": "dev",
        "development": "dev",
        "staging": "staging",
        "production": "prod",
        "prod": "prod",
    }
    env = env_map.get(env, env)

    logger.error(f"❌ Failed to load database configuration from Secret Manager: {e}")
    logger.error(f"   Environment: {env}")
    logger.error("   Ensure ALL required secrets exist in Secret Manager:")
    logger.error(f"     - maxikash-apification-{env}-mysql-user")
    logger.error(f"     - maxikash-apification-{env}-mysql-password")
    logger.error(f"     - maxikash-apification-{env}-mysql-host")
    logger.error(f"     - maxikash-apification-{env}-mysql-port")
    logger.error(f"     - maxikash-apification-{env}-mysql-database")
    logger.error(f"     - maxikash-apification-{env}-mysql-charset")
    logger.error("")
    logger.error("   Create secrets with:")
    logger.error(
        f"     echo -n 'maxikash_user' | gcloud secrets create maxikash-apification-{env}-mysql-user --data-file=-"
    )
    logger.error(
        f"     echo -n 'password' | gcloud secrets create maxikash-apification-{env}-mysql-password --data-file=-"
    )
    logger.error(
        f"     echo -n 'localhost' | gcloud secrets create maxikash-apification-{env}-mysql-host --data-file=-"
    )
    logger.error(
        f"     echo -n '3306' | gcloud secrets create maxikash-apification-{env}-mysql-port --data-file=-"
    )
    logger.error(
        f"     echo -n 'maxikash_apification' | gcloud secrets create maxikash-apification-{env}-mysql-database --data-file=-"
    )
    logger.error(
        f"     echo -n 'utf8mb4' | gcloud secrets create maxikash-apification-{env}-mysql-charset --data-file=-"
    )
    raise

# Declarative base for models
Base = declarative_base()

# Detect if running in Cloud Run (serverless) or Compute Engine (VM)
# Cloud Run sets K_SERVICE environment variable
is_cloud_run = os.getenv("K_SERVICE") is not None

# Create async engine with connection pooling (READ-ONLY)
# For Compute Engine (persistent VM), use connection pooling
# For serverless (Cloud Run), use NullPool instead
#
# IMPORTANT: This engine is configured as READ-ONLY for security
# - Execution options set to readonly=True
# - Session factory configured as read-only

# Connection arguments (can be customized per driver if needed)
connect_args = {}

# Configure engine based on environment
if is_cloud_run:
    logger.info("🌐 Detected Cloud Run - using NullPool (no connection pooling)")
    engine = create_async_engine(
        db_url,
        echo=settings.db_echo,  # Log SQL queries (debug only)
        poolclass=NullPool,  # No pooling for serverless (new connection per request)
        future=True,  # Use SQLAlchemy 2.0 style
        # READ-ONLY configuration
        execution_options={"readonly": True},  # Mark engine as read-only
        connect_args=connect_args,
    )
else:
    logger.info("🖥️ Detected persistent VM - using AsyncAdaptedQueuePool")
    engine = create_async_engine(
        db_url,
        echo=settings.db_echo,  # Log SQL queries (debug only)
        poolclass=AsyncAdaptedQueuePool,  # Connection pooling for persistent VM
        pool_size=settings.db_pool_size,  # Base connections (default: 5)
        max_overflow=settings.db_max_overflow,  # Extra connections (default: 10)
        pool_timeout=settings.db_pool_timeout,  # Connection wait timeout (default: 30s)
        pool_recycle=3600,  # Recycle connections after 1 hour (prevents stale connections)
        pool_pre_ping=True,  # Verify connections before use (prevents stale connections)
        future=True,  # Use SQLAlchemy 2.0 style
        # READ-ONLY configuration
        execution_options={"readonly": True},  # Mark engine as read-only
        connect_args={
            "connect_timeout": 10,  # Connection timeout (10s) - Only timeout supported by aiomysql
        },
    )

# Session factory (READ-ONLY)
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Don't expire objects after commit
    autocommit=False,  # Manual transaction control (not needed for read-only but kept for safety)
    autoflush=False,  # Manual flush control
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency for getting async database sessions (READ-ONLY).

    ⚠️ IMPORTANT: This session is READ-ONLY. Any attempt to INSERT, UPDATE, or DELETE
    will raise an error at the MySQL level.

    Yields:
        AsyncSession: Database session (read-only)

    Example:
        @app.get("/ofertas")
        async def get_ofertas(db: AsyncSession = Depends(get_db)):
            result = await db.execute(select(Oferta).limit(10))
            return result.scalars().all()

    Raises:
        Exception: If any write operation (INSERT, UPDATE, DELETE) is attempted
    """
    async with AsyncSessionLocal() as session:
        try:
            # Set session to READ ONLY explicitly (additional safety layer)
            # Para MySQL, usamos la sintaxis correcta
            await session.execute(text("SET SESSION TRANSACTION READ ONLY"))

            yield session

            # NOTE: commit() is a no-op for read-only sessions
            # Kept for code consistency but has no effect
            await session.commit()
        except Exception as e:
            # Log the error for debugging
            logger.error(f"Database session error: {e}")
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """
    Initialize database (READ-ONLY).

    ⚠️ IMPORTANT: This connection is READ-ONLY.
    - Tables will NOT be created (database is managed externally)
    - Only imports models to register them with SQLAlchemy
    - Verifies connection to the database

    For table creation/migrations, use Alembic or manage externally.
    """
    # Import all models here to ensure they're registered with SQLAlchemy
    from app.models import Oferta  # noqa: F401

    # Verify database connection (read-only test)
    try:
        async with engine.connect() as conn:
            # Simple read-only query to verify connection
            result = await conn.execute(text("SELECT 1 AS test"))
            test_value = result.scalar()
            if test_value == 1:
                logger.info("✅ Database connection verified (READ-ONLY mode)")
            else:
                logger.warning("⚠️ Database connection test returned unexpected value")
    except Exception as e:
        logger.error(f"❌ Failed to verify database connection: {e}")
        raise

    # DO NOT create tables - this is a READ-ONLY connection
    logger.info("ℹ️ Database initialized in READ-ONLY mode (no table creation)")


async def close_db() -> None:
    """
    Close database connections.

    Call on application shutdown.
    Gracefully closes all connections in the pool.
    """
    await engine.dispose()
    logger.info("Database connections closed")
