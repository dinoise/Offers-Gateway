"""
API v1 Router

Combines all v1 API routes.
"""

from fastapi import APIRouter

from app.api.v1.routes import health, ofertas, rbac

# Create main v1 router
api_router = APIRouter()

# Include all route modules
api_router.include_router(
    health.router,
    tags=["Health"],
)

api_router.include_router(
    ofertas.router,
    tags=["Ofertas"],
)

api_router.include_router(
    rbac.router,
    tags=["RBAC"],
)
