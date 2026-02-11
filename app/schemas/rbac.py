"""
RBAC Schemas.

Pydantic models for RBAC context and validation responses.
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict

from app.schemas.base import ResponseBase


class RolInfo(BaseModel):
    """Role information from database (dynamic)."""
    pk_rol: int = Field(..., description="Role primary key")
    rol_nombre: Optional[str] = Field(None, description="Role name from DB")
    rol_descripcion: Optional[str] = Field(None, description="Role description from DB")
    estatus: Optional[int] = Field(None, description="Role status (0=inactive, 1=active)")
    hierarchy_level: int = Field(..., ge=1, le=9, description="Hierarchy level (1=highest, 9=lowest)")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "pk_rol": 4,
                "rol_nombre": "PROMOTOR",
                "rol_descripcion": "Promotor de ventas",
                "estatus": 1,
                "hierarchy_level": 8
            }
        }
    )


class DivisionalInfo(BaseModel):
    """Divisional organization unit information."""
    id_divisional: int = Field(..., description="Divisional primary key")
    nombre: Optional[str] = Field(None, description="Divisional name")
    clave: Optional[str] = Field(None, description="Divisional code")
    estatus: Optional[int] = Field(None, description="Divisional status")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id_divisional": 1,
                "nombre": "DIVISION NORTE",
                "clave": "DN",
                "estatus": 1
            }
        }
    )


class RegionalInfo(BaseModel):
    """Regional organization unit information."""
    id_regional: int = Field(..., description="Regional primary key")
    nombre: Optional[str] = Field(None, description="Regional name")
    clave: Optional[str] = Field(None, description="Regional code")
    estatus: Optional[int] = Field(None, description="Regional status")
    fk_divisional: Optional[int] = Field(None, description="Parent divisional ID")
    divisional: Optional[DivisionalInfo] = Field(None, description="Parent divisional info")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id_regional": 5,
                "nombre": "REGIONAL MONTERREY",
                "clave": "MTY",
                "estatus": 1,
                "fk_divisional": 1,
                "divisional": {
                    "id_divisional": 1,
                    "nombre": "DIVISION NORTE",
                    "clave": "DN",
                    "estatus": 1
                }
            }
        }
    )


class NivelAsignado(BaseModel):
    """Geographic level assignment information."""
    id_entidad: int = Field(..., description="Entity ID")
    nombre_entidad: str = Field(..., description="Entity name (e.g., SUPERVISIÓN 3)")
    fk_nivel: int = Field(..., description="Nivel ID")
    nivel_nombre: str = Field(..., description="Nivel name (e.g., SUPERVISIÓN)")
    nivel_orden: Optional[int] = Field(None, description="Nivel orden (1-6 in prod, used for dynamic hierarchy)")
    hierarchy_level_geografico: int = Field(..., description="Hierarchy level from geographic assignment")
    id_parent: Optional[int] = Field(None, description="Parent entity ID")
    fk_regional: Optional[int] = Field(None, description="Regional ID from usuario_nivel")
    fk_divisional: Optional[int] = Field(None, description="Divisional ID from usuario_nivel")
    regional: Optional[RegionalInfo] = Field(None, description="Regional information")
    divisional: Optional[DivisionalInfo] = Field(None, description="Divisional information")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id_entidad": 46,
                "nombre_entidad": "SUPERVISIÓN 3",
                "fk_nivel": 2,
                "nivel_nombre": "SUPERVISIÓN",
                "nivel_orden": 2,
                "hierarchy_level_geografico": 5,
                "id_parent": 45,
                "fk_regional": 5,
                "fk_divisional": 1,
                "regional": {
                    "id_regional": 5,
                    "nombre": "REGIONAL MONTERREY",
                    "clave": "MTY",
                    "estatus": 1,
                    "fk_divisional": 1
                },
                "divisional": {
                    "id_divisional": 1,
                    "nombre": "DIVISION NORTE",
                    "clave": "DN",
                    "estatus": 1
                }
            }
        }
    )


class OfertasResumen(BaseModel):
    """Summary of user's active ofertas for context."""
    ofertas_por_etapa: Dict[str, int] = Field(
        ...,
        description="Count of active ofertas grouped by etapa",
        examples=[{"SOLICITUD": 3, "ANALISIS": 2, "FIRMADO": 1}]
    )
    total_ofertas_activas: int = Field(
        ...,
        description="Total count of active ofertas",
        ge=0,
        examples=[6]
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ofertas_por_etapa": {
                    "SOLICITUD": 3,
                    "ANALISIS": 2,
                    "FIRMADO": 1
                },
                "total_ofertas_activas": 6
            }
        }
    )


class RBACContext(BaseModel):
    """
    Complete RBAC context for a user.

    Contains all information needed to apply row-level security filters.
    Combines role-based and geographic-based hierarchy levels.
    """
    username: str = Field(..., description="Username in MaxiKash system")
    user_pk: int = Field(..., description="Primary key of user")
    role_id: Optional[int] = Field(None, description="Role ID from usuario.fk_rol")
    role_name: str = Field(..., description="Role name from DB (dynamic)")
    rol_info: Optional[RolInfo] = Field(None, description="Complete role information from DB")

    # Hierarchy levels
    hierarchy_level: int = Field(..., ge=1, le=9, description="Final hierarchy level (combined from role + geographic)")
    hierarchy_level_source: str = Field(..., description="Source of final level: 'role', 'geographic', or 'combined'")
    hierarchy_level_role: int = Field(..., description="Hierarchy level from role")
    hierarchy_level_geografico: Optional[int] = Field(None, description="Hierarchy level from geographic assignment")

    # Scopes
    data_scope: str = Field(..., description="Data scope (e.g., national, personal_clients)")
    geographic_scope: str = Field(..., description="Geographic scope (e.g., national, single_branch)")

    # Assignments
    sucursal_id: Optional[int] = Field(None, description="Branch ID from usuario.fk_sucursal")
    distribuidor_id: Optional[int] = Field(None, description="Distributor ID from sucursal.fk_distribuidor")
    nivel_asignado: Optional[NivelAsignado] = Field(None, description="Geographic level assignment details")

    # Status
    estatus: Optional[str] = Field(None, description="User status")

    # Ofertas summary
    ofertas_resumen: Optional[OfertasResumen] = Field(
        None,
        description="Summary of user's active ofertas (count by etapa, totals)"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "FRIDA.S",
                "user_pk": 12345,
                "role_id": 4,
                "role_name": "PROMOTOR",
                "hierarchy_level": 5,
                "hierarchy_level_source": "geographic",
                "hierarchy_level_role": 8,
                "hierarchy_level_geografico": 5,
                "data_scope": "personal_clients",
                "geographic_scope": "multi_branch",
                "sucursal_id": 45,
                "distribuidor_id": 2,
                "nivel_asignado": {
                    "id_entidad": 46,
                    "nombre_entidad": "SUPERVISIÓN 3",
                    "fk_nivel": 11,
                    "nivel_nombre": "SUPERVISIÓN",
                    "hierarchy_level_geografico": 5,
                    "id_parent": 45
                },
                "estatus": "1",
                "ofertas_resumen": {
                    "ofertas_por_etapa": {
                        "SOLICITUD": 3,
                        "ANALISIS": 2,
                        "FIRMADO": 1
                    },
                    "total_ofertas_activas": 6,
                    "monto_total_financiado": 240000.00
                }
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
