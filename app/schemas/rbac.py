"""
RBAC Schemas.

Pydantic models for RBAC context and validation responses.
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional

from app.schemas.base import ResponseBase


class RBACContext(BaseModel):
    """
    Complete RBAC context for a user.

    Contains all information needed to apply row-level security filters.
    """
    username: str = Field(..., description="Username in MaxiKash system")
    user_pk: int = Field(..., description="Primary key of user")
    role_id: Optional[int] = Field(None, description="Role ID from usuario.fk_rol")
    role_name: str = Field(..., description="Role name (e.g., PROMOTOR, GERENTE)")
    hierarchy_level: int = Field(..., ge=1, le=9, description="Hierarchy level (1=highest, 9=lowest)")
    data_scope: str = Field(..., description="Data scope (e.g., national, personal_clients)")
    geographic_scope: str = Field(..., description="Geographic scope (e.g., national, single_branch)")
    sucursal_id: Optional[int] = Field(None, description="Branch ID from usuario.fk_sucursal")
    distribuidor_id: Optional[int] = Field(None, description="Distributor ID from sucursal.fk_distribuidor")
    estatus: Optional[str] = Field(None, description="User status")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "FRIDA.S",
                "user_pk": 12345,
                "role_id": 4,
                "role_name": "PROMOTOR",
                "hierarchy_level": 8,
                "data_scope": "personal_clients",
                "geographic_scope": "single_branch",
                "sucursal_id": 45,
                "distribuidor_id": 2,
                "estatus": "1"
            }
        }
    )


class RBACContextResponse(ResponseBase):
    """Response schema for RBAC context endpoint."""
    data: RBACContext


class AccessValidation(BaseModel):
    """Access validation result."""
    username: str = Field(..., description="Username that was validated")
    resource_type: str = Field(..., description="Resource type that was checked")
    has_access: bool = Field(..., description="Whether user has access to resource")
    hierarchy_level: int = Field(..., description="User's hierarchy level")
    message: str = Field(..., description="Human-readable message")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "FRIDA.S",
                "resource_type": "ofertas",
                "has_access": True,
                "hierarchy_level": 8,
                "message": "User has access to ofertas"
            }
        }
    )


class AccessValidationResponse(ResponseBase):
    """Response schema for access validation endpoint."""
    data: AccessValidation
