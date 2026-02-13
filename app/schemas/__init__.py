"""
Pydantic schemas for request/response validation.

Schemas define the structure of data entering and leaving the API.
"""

from .base import ErrorResponse, PaginatedResponse, ResponseBase
from .oferta import (
    OfertaDetailResponse,
    OfertaListResponse,
    OfertaQueryParams,
    OfertaResponse,
    OfertaStatsResponse,
)
from .rbac import (
    AccessValidation,
    AccessValidationResponse,
    NivelAsignado,
    RBACContext,
    RBACContextResponse,
)

__all__ = [
    # Base schemas
    'ResponseBase',
    'PaginatedResponse',
    'ErrorResponse',
    # Oferta schemas
    'OfertaResponse',
    'OfertaDetailResponse',
    'OfertaListResponse',
    'OfertaStatsResponse',
    'OfertaQueryParams',
    # RBAC schemas
    'NivelAsignado',
    'RBACContext',
    'RBACContextResponse',
    'AccessValidation',
    'AccessValidationResponse',
]
