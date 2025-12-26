"""
RBAC Routes.

Endpoints for RBAC context and access validation.
Provides information about user permissions and hierarchy levels.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.rbac_service import RBACService
from app.schemas.rbac import RBACContextResponse, AccessValidationResponse
from app.schemas.base import ErrorResponse

router = APIRouter(prefix="/rbac", tags=["RBAC"])


def get_rbac_service(db: AsyncSession = Depends(get_db)) -> RBACService:
    """
    Dependency to get RBACService instance.

    Args:
        db: Database session from dependency

    Returns:
        RBACService instance
    """
    return RBACService(db)


@router.get(
    "/context/{username}",
    response_model=RBACContextResponse | ErrorResponse,
    responses={
        200: {"description": "RBAC context retrieved successfully"},
        404: {"model": ErrorResponse, "description": "User not found"},
        500: {"model": ErrorResponse, "description": "Internal server error"}
    },
    summary="Get RBAC Context",
    description="""
    Get complete RBAC context for a username.

    This endpoint allows the agent platform to fetch RBAC context including:
    - Role and hierarchy level
    - Data and geographic scope
    - Sucursal and distribuidor assignments

    The context can be used to build X-RBAC-Filters headers for subsequent requests.
    """
)
async def get_user_rbac_context(
    username: str,
    service: RBACService = Depends(get_rbac_service)
) -> RBACContextResponse | ErrorResponse:
    """
    Get complete RBAC context for a username.

    Args:
        username: Username to lookup
        service: RBAC service instance

    Returns:
        RBACContextResponse with complete user context
    """
    return await service.get_user_context(username)


@router.get(
    "/validate/{username}",
    response_model=AccessValidationResponse | ErrorResponse,
    responses={
        200: {"description": "Access validation completed"},
        404: {"model": ErrorResponse, "description": "User not found"},
        500: {"model": ErrorResponse, "description": "Internal server error"}
    },
    summary="Validate User Access",
    description="""
    Validate if a user has access to a specific resource type.

    Checks the user's role and hierarchy level against the access matrix
    to determine if they can access the requested resource type.

    Common resource types:
    - ofertas: Offer data
    - personas: Person/customer data
    - financial_data: Strategic financial information
    - sensitive_metrics: Performance and operational metrics
    - analytical_tools: Data analysis and reporting tools
    """
)
async def validate_user_access(
    username: str,
    resource_type: str = "ofertas",
    service: RBACService = Depends(get_rbac_service)
) -> AccessValidationResponse | ErrorResponse:
    """
    Validate if user has access to a specific resource type.

    Args:
        username: Username to validate
        resource_type: Type of resource to check access for
        service: RBAC service instance

    Returns:
        AccessValidationResponse with validation result
    """
    return await service.validate_user_access(username, resource_type)
