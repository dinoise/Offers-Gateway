"""
Pydantic schemas for request/response validation.

Schemas define the structure of data entering and leaving the API.
"""

from .base import ResponseBase, PaginatedResponse, ErrorResponse
from .oferta import (
    OfertaBase,
    OfertaResponse,
    OfertaDetailResponse,
    OfertaListResponse,
    OfertaStatsResponse,
    OfertaQueryParams,
)
from .rbac import (
    NivelAsignado,
    RBACContext,
    RBACContextResponse,
    AccessValidation,
    AccessValidationResponse,
)

__all__ = [
    # Base schemas
    'ResponseBase',
    'PaginatedResponse',
    'ErrorResponse',
    # Oferta schemas
    'OfertaBase',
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
