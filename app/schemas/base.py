"""
Base Pydantic schemas for common response patterns.

These base schemas provide consistent response structures across all endpoints.
"""

from typing import Generic, TypeVar, Any, Dict, List
from pydantic import BaseModel, Field, ConfigDict


class ResponseBase(BaseModel):
    """Base response schema with status."""

    status: str = Field(
        ...,
        description="Response status: 'success' or 'error'",
        examples=["success"]
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "status": "success"
            }
        }
    )


class ErrorResponse(ResponseBase):
    """Error response schema."""

    status: str = Field(
        default="error",
        description="Response status (always 'error')"
    )
    message: str = Field(
        ...,
        description="Error message describing what went wrong",
        examples=["Resource not found or access denied"]
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "error",
                "message": "Oferta no encontrada o no tienes permiso para verla"
            }
        }
    )


T = TypeVar('T')


class DataResponse(ResponseBase, Generic[T]):
    """Generic response with data payload."""

    data: T = Field(
        ...,
        description="Response data payload"
    )


class PaginatedResponse(ResponseBase, Generic[T]):
    """Paginated response with count and data list."""

    count: int = Field(
        ...,
        description="Total number of items in response",
        ge=0,
        examples=[10]
    )
    data: List[T] = Field(
        ...,
        description="List of data items"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "success",
                "count": 2,
                "data": []
            }
        }
    )


class RBACFiltersInfo(BaseModel):
    """RBAC filters information for transparency."""

    username: str = Field(
        ...,
        description="Username that made the request",
        examples=["juan.perez"]
    )
    hierarchy_level: int = Field(
        ...,
        description="User's hierarchy level (1=highest, 9=lowest)",
        ge=1,
        le=9,
        examples=[8]
    )
    data_scope: str = Field(
        ...,
        description="User's data access scope",
        examples=["personal_clients"]
    )
    geographic_scope: str = Field(
        ...,
        description="User's geographic access scope",
        examples=["single_branch"]
    )
    filter_type: str = Field(
        ...,
        description="Type of filter applied",
        examples=["personal", "regional", "full_access"]
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "juan.perez",
                "hierarchy_level": 8,
                "data_scope": "personal_clients",
                "geographic_scope": "single_branch",
                "filter_type": "personal"
            }
        }
    )
