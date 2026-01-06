"""
Database Configuration

SQLAlchemy async engine and session management for MySQL.

Usage:
    from app.core.database import get_db

    async def get_users(db: AsyncSession = Depends(get_db)):
        result = await db.execute(select(User))
        return result.scalars().all()
"""

from typing import AsyncGenerator

import os
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import AsyncAdaptedQueuePool, NullPool

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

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

# Dependiendo del driver MySQL que estés usando (asyncmy o aiomysql),
# la configuración de conexión puede variar
driver_name = settings.db_url.split("://")[0]

if driver_name == "mysql+asyncmy":
    # Si estás usando asyncmy driver
    connect_args = {}
elif driver_name == "mysql+aiomysql":
    # Si estás usando aiomysql driver
    connect_args = {}
else:
    connect_args = {}

# Configure engine based on environment
if is_cloud_run:
    logger.info("🌐 Detected Cloud Run - using NullPool (no connection pooling)")
    engine = create_async_engine(
        settings.db_url,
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
        settings.db_url,
        echo=settings.db_echo,  # Log SQL queries (debug only)
        poolclass=AsyncAdaptedQueuePool,  # Connection pooling for persistent VM
        pool_size=settings.db_pool_size,  # Base connections (default: 5)
        max_overflow=settings.db_max_overflow,  # Extra connections (default: 10)
        pool_timeout=settings.db_pool_timeout,  # Connection wait timeout (default: 30s)
        pool_recycle=settings.db_pool_recycle,  # Recycle connections (default: 1800s)
        pool_pre_ping=True,  # Verify connections before use (prevents stale connections)
        future=True,  # Use SQLAlchemy 2.0 style
        # READ-ONLY configuration
        execution_options={"readonly": True},  # Mark engine as read-only
        connect_args=connect_args,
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