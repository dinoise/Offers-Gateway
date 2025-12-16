"""
MaxiKash APIFication - Main Application

FastAPI application entry point.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core import settings, setup_logging, get_logger, init_db, close_db
from app.api.v1.router import api_router

# Initialize logging BEFORE creating the app
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Lifespan context manager for application startup and shutdown.

    Handles:
    - Startup: Initialize resources, log application start
    - Shutdown: Cleanup resources, log application shutdown

    Reference:
    - FastAPI Lifespan: https://fastapi.tiangolo.com/advanced/events/
    - Long-running tasks: https://github.com/fastapi/fastapi/discussions/7930
    """
    # ==================== STARTUP ====================
    logger.info("=" * 60)
    logger.info(f"🚀 {settings.app_name} v{settings.app_version} - STARTING")
    logger.info(f"📝 Environment: {settings.environment}")
    logger.info(f"🔍 Debug Mode: {settings.debug}")
    logger.info(f"📊 Log Level: {settings.effective_log_level}")
    logger.info(f"🌐 API Prefix: {settings.api_v1_prefix}")
    logger.info(f"📚 Docs available at: /docs")
    logger.info("=" * 60)

    # Initialize database
    try:
        logger.info("💾 Initializing database connection pool...")
        await init_db()
        logger.info(f"✅ Database connected: {settings.mysql_host}:{settings.mysql_port}/{settings.mysql_database}")
        logger.info(f"📊 Pool config: size={settings.db_pool_size}, max_overflow={settings.db_max_overflow}")
    except Exception as e:
        logger.error(f"❌ Failed to initialize database: {e}")
        # Don't fail startup - let the app start without DB for health checks
        logger.warning("⚠️  Application starting without database connection")

    yield  # Application runs here

    # ==================== SHUTDOWN ====================
    logger.info("=" * 60)
    logger.info(f"🛑 {settings.app_name} - SHUTTING DOWN")
    logger.info("=" * 60)

    # Close database connections
    try:
        logger.info("💾 Closing database connections...")
        await close_db()
        logger.info("✅ Database connections closed")
    except Exception as e:
        logger.error(f"❌ Error closing database: {e}")


def create_application() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        FastAPI: Configured application instance
    """
    logger.info(f"Creating FastAPI application: {settings.app_name} v{settings.app_version}")
    logger.info(f"Environment: {settings.environment}, Debug: {settings.debug}")

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="MaxiKash APIFication - FastAPI Backend Service",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,  # Use lifespan context manager
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # TODO: Configure allowed origins
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include API router
    app.include_router(api_router, prefix=settings.api_v1_prefix)

    logger.info("FastAPI application created successfully")
    return app


# Create application instance
app: FastAPI = create_application()


@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint.

    Returns:
        Status information
    """
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "timestamp": datetime.now(),
    }

@app.get("/", tags=["Root"])
async def root():
    """Root endpoint."""
    logger.debug("Root endpoint accessed")
    return {
        "message": f"Welcome to {settings.app_name}",
        "version": settings.app_version,
        "docs": "/docs",
    }
