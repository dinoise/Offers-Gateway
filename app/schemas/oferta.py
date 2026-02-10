"""
Oferta Pydantic schemas for request/response validation.

Defines the structure of Oferta data in API requests and responses.
"""

from datetime import datetime
from typing import Optional, Dict
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict

from .base import ResponseBase, RBACFiltersInfo


# ============================================================================
# Request Schemas (Input Validation)
# ============================================================================

class OfertaQueryParams(BaseModel):
    """Query parameters for filtering ofertas - Single route with multiple capabilities."""

    # Filtros básicos
    etapa: Optional[str] = Field(
        None,
        description="Filter by etapa (workflow stage)",
        max_length=50,
        examples=["Captura", "Autorización", "Entrega"]
    )
    estatus: Optional[str] = Field(
        None,
        description="Filter by estatus (status)",
        max_length=50,
        examples=["Activo", "Cancelado"]
    )

    # Búsquedas por entidades (para agente de IA)
    sucursal_nombre: Optional[str] = Field(
        None,
        description="Search by sucursal name (fuzzy match). Requires level 1-4.",
        max_length=200,
        examples=["Vento Morelia Chapultepec"]
    )
    cliente_nombre: Optional[str] = Field(
        None,
        description="Search by client name (fuzzy match). Available to all levels.",
        max_length=200,
        examples=["Juan Pérez"]
    )
    distribuidor_nombre: Optional[str] = Field(
        None,
        description="Search by distribuidor name. Requires level 1-4.",
        max_length=200,
        examples=["Italika Guadalajara"]
    )

    # Filtros de fecha
    fecha_desde: Optional[str] = Field(
        None,
        description="Start date filter (YYYY-MM-DD)",
        pattern=r"^\d{4}-\d{2}-\d{2}$",
        examples=["2024-01-01"]
    )
    fecha_hasta: Optional[str] = Field(
        None,
        description="End date filter (YYYY-MM-DD)",
        pattern=r"^\d{4}-\d{2}-\d{2}$",
        examples=["2024-12-31"]
    )

    # Filtros de monto
    monto_min: Optional[float] = Field(
        None,
        description="Minimum amount to finance",
        ge=0,
        examples=[50000.00]
    )
    monto_max: Optional[float] = Field(
        None,
        description="Maximum amount to finance",
        ge=0,
        examples=[100000.00]
    )

    # Paginación
    limit: int = Field(
        default=50,
        description="Maximum number of results to return",
        ge=1,
        le=1000,
        examples=[50]
    )
    offset: int = Field(
        default=0,
        description="Offset for pagination",
        ge=0,
        examples=[0]
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "etapa": "Captura",
                    "estatus": "Activo",
                    "limit": 50
                },
                {
                    "sucursal_nombre": "Vento Morelia Chapultepec",
                    "limit": 20
                },
                {
                    "cliente_nombre": "Juan Pérez",
                    "fecha_desde": "2024-01-01",
                    "fecha_hasta": "2024-12-31"
                },
                {
                    "etapa": "autorizada",
                    "monto_min": 50000,
                    "limit": 100
                }
            ]
        }
    )


# ============================================================================
# Response Schemas (Output Validation)
# ============================================================================

class OfertaSummary(BaseModel):
    """Summary view of Oferta (for list endpoints) - User-friendly format."""

    id_oferta: int = Field(
        ...,
        description="Unique identifier for the oferta",
        examples=[12345]
    )

    etapa: Optional[str] = Field(
        None,
        description="Current workflow stage",
        examples=["Captura"]
    )

    # Nombres legibles
    cliente_nombre: Optional[str] = Field(
        None,
        description="Nombre completo del cliente",
        examples=["Juan Pérez García"]
    )

    monto_financiar: Optional[float] = Field(
        None,
        description="Monto a financiar",
        examples=[40000.00]
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id_oferta": 12345,
                "etapa": "Captura",
                "cliente_nombre": "Juan Pérez García",
                "monto_financiar": 40000.00
            }
        }
    )


class OfertaDetail(OfertaSummary):
    """Detailed view of Oferta (for single item endpoints) - User-friendly format."""

    # Información del promotor
    numero_promotor: Optional[str] = Field(
        None,
        description="Número de promotor",
        examples=["PROM-001"]
    )

    # Información de la motocicleta
    modelo_moto: Optional[str] = Field(
        None,
        description="Modelo de la motocicleta",
        examples=["Honda Wave 110"]
    )
    marca_moto: Optional[str] = Field(
        None,
        description="Marca de la motocicleta",
        examples=["Honda"]
    )

    # Información financiera detallada
    enganche: Optional[float] = Field(
        None,
        description="Monto del enganche (pago inicial)",
        examples=[10000.00]
    )
    semanas: Optional[int] = Field(
        None,
        description="Número de semanas de financiamiento",
        examples=[52]
    )

    # Fechas adicionales de la oferta
    fecha_apertura: Optional[datetime] = Field(
        None,
        description="Fecha de apertura de la oferta"
    )
    fecha_primer_pago: Optional[datetime] = Field(
        None,
        description="Fecha programada del primer pago"
    )

    # Información de sucursal
    sucursal_nombre: Optional[str] = Field(
        None,
        description="Nombre de la sucursal donde se creó la oferta",
        examples=["Vento Morelia Chapultepec"]
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id_oferta": 12345,
                "etapa": "Captura",
                "estatus": "Activo",
                "fecha_hora": "2024-01-15T10:30:00",
                "cliente_id": 5678,
                "cliente_nombre": "Juan Pérez García",
                "creado_por_id": 42,
                "creado_por": "María López",
                "fecha_creacion": "2024-01-15T10:30:00",
                "fecha_modificacion": "2024-01-16T14:20:00",
                "numero_promotor": "PROM-001",
                "modelo_moto": "Honda Wave 110",
                "marca_moto": "Honda",
                "precio_moto": 50000.00,
                "enganche": 10000.00,
                "monto_financiar": 40000.00,
                "semanas": 52,
                "fecha_apertura": "2024-01-15T00:00:00",
                "fecha_primer_pago": "2024-02-01T00:00:00",
                "sucursal_nombre": "Vento Morelia Chapultepec"
            }
        }
    )


# ============================================================================
# API Response Schemas
# ============================================================================

class OfertaListResponse(ResponseBase):
    """Response schema for list of ofertas."""

    count: int = Field(
        ...,
        description="Total number of ofertas returned",
        ge=0,
        examples=[5]
    )
    data: list[OfertaSummary] = Field(
        ...,
        description="List of ofertas"
    )
    filters_applied: RBACFiltersInfo = Field(
        ...,
        description="RBAC filters that were applied to the query"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "success",
                "count": 2,
                "data": [
                    {
                        "id_oferta": 12345,
                        "etapa": "Captura",
                        "estatus": "Activo",
                        "fecha_hora": "2024-01-15T10:30:00",
                        "fk_persona": 5678,
                        "fk_usuario_creacion": 42,
                        "precio_moto": 50000.00,
                        "monto_financiar": 40000.00
                    }
                ],
                "filters_applied": {
                    "username": "juan.perez",
                    "hierarchy_level": 8,
                    "data_scope": "personal_clients",
                    "geographic_scope": "single_branch",
                    "filter_type": "personal"
                }
            }
        }
    )


class OfertaDetailResponse(ResponseBase):
    """Response schema for single oferta detail."""

    data: OfertaDetail = Field(
        ...,
        description="Detailed oferta information"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "success",
                "data": {
                    "id_oferta": 12345,
                    "etapa": "Captura",
                    "estatus": "Activo",
                    "fecha_hora": "2024-01-15T10:30:00",
                    "fk_persona": 5678,
                    "fk_usuario_creacion": 42,
                    "numero_promotor": "PROM-001",
                    "modelo_moto": "Honda Wave 110",
                    "marca_moto": "Honda",
                    "precio_moto": 50000.00,
                    "enganche": 10000.00,
                    "monto_financiar": 40000.00,
                    "semanas": 52
                }
            }
        }
    )


class OfertaStatsResponse(ResponseBase):
    """Response schema for oferta statistics."""

    stats: Dict[str, int] = Field(
        ...,
        description="Statistics grouped by etapa (stage)",
        examples=[{"Captura": 5, "Autorización": 3, "Entrega": 2}]
    )
    total: int = Field(
        ...,
        description="Total number of ofertas across all etapas",
        ge=0,
        examples=[10]
    )
    filters_applied: RBACFiltersInfo = Field(
        ...,
        description="RBAC filters that were applied to the query"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "success",
                "stats": {
                    "Captura": 5,
                    "Autorización": 3,
                    "Entrega": 2
                },
                "total": 10,
                "filters_applied": {
                    "username": "juan.perez",
                    "hierarchy_level": 8,
                    "data_scope": "personal_clients",
                    "geographic_scope": "single_branch",
                    "filter_type": "personal"
                }
            }
        }
    )


# ============================================================================
# Reembolsos Pendientes Schemas
# ============================================================================

class ReembolsoPendienteItem(BaseModel):
    """Detail of a single oferta pending reimbursement."""

    id_oferta: int = Field(
        ...,
        description="Unique identifier for the oferta",
        examples=[12345]
    )
    cliente_nombre: Optional[str] = Field(
        None,
        description="Nombre completo del cliente",
        examples=["Juan Pérez García"]
    )
    monto_financiar: Optional[float] = Field(
        None,
        description="Monto a financiar",
        examples=[40000.00]
    )

    model_config = ConfigDict(from_attributes=True)


class ReembolsoPendienteResponse(ResponseBase):
    """Response schema for pending reimbursements summary."""

    cantidad: int = Field(
        ...,
        description="Cantidad total de ofertas pendientes de reembolso",
        ge=0,
        examples=[25]
    )
    total_deuda: float = Field(
        ...,
        description="Suma total de montos a financiar de todas las ofertas pendientes de reembolso",
        ge=0,
        examples=[120000.00]
    )
    limit: int = Field(
        ...,
        description="Límite de resultados por página",
        examples=[10]
    )
    offset: int = Field(
        ...,
        description="Offset de paginación",
        examples=[0]
    )
    ofertas: list[ReembolsoPendienteItem] = Field(
        ...,
        description="Detalle de cada oferta pendiente de reembolso (paginado)"
    )
    filters_applied: RBACFiltersInfo = Field(
        ...,
        description="RBAC filters that were applied to the query"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "success",
                "cantidad": 25,
                "total_deuda": 800000.00,
                "limit": 10,
                "offset": 0,
                "ofertas": [
                    {
                        "id_oferta": 123,
                        "cliente_nombre": "Juan Pérez García",
                        "monto_financiar": 40000.00
                    },
                    {
                        "id_oferta": 456,
                        "cliente_nombre": "María López Sánchez",
                        "monto_financiar": 40000.00
                    }
                ],
                "filters_applied": {
                    "username": "juan.perez",
                    "hierarchy_level": 8,
                    "data_scope": "personal_clients",
                    "geographic_scope": "single_branch",
                    "filter_type": "personal"
                }
            }
        }
    )


# ============================================================================
# Convenience Response Types
# ============================================================================

OfertaResponse = OfertaSummary  # Alias for backward compatibility
