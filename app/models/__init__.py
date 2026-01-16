"""
Models Package

Import all models here to ensure they're registered with SQLAlchemy.
Models must be imported before creating tables or migrations.

Model Organization:
    - base: Base classes and mixins
    - persona: Person/Customer information
    - usuario: System users
    - oferta: Credit offers/applications
    - catalogos: Reference catalogs (stages, motives, statuses)
    - etapas_control: Workflow control and role permissions
    - bitacoras: Audit trails for offers, persons, and stages
    - documentos: Document management for offers and persons
    - complementarios: Branch offices, distributors, and additional person data
    - rol: User roles
"""

# Base
from app.models.base import Base, StatusMixin, TimestampMixin, UserTrackingMixin

# Core Entities
from app.models.rol import Rol
from app.models.persona import Persona
from app.models.usuario import Usuario
from app.models.oferta import Oferta

# Reference Catalogs
from app.models.catalogos import Etapas, Motivos, EstatusEtapa

# Workflow Control
from app.models.etapas_control import EtapasRol, EtapasMotivos
# EtapasRolGenerico and EtapasRolVento only exist in development database
from app.models.etapas_control import EtapasRolGenerico, EtapasRolVento  # May be None in production

# Audit Trails
from app.models.bitacoras import (
    OfertaBitacora,
    BitacoraUsuarioEtapa,
    BitacoraEstatusEtapa,
    PersonaBitacora,
)

# Documents
from app.models.documentos import OfertaDocumentos, PersonaDocumentos

# Complementary
from app.models.complementarios import (
    Sucursal,
    Distribuidor,
    PersonaAdicionales,
    PersonaBuro,
    PersonaQuash,
    PersonaCirculo,
)

# Geographic Hierarchy
from app.models.nivel import Nivel, Entidad, UsuarioNivel

# Regional/Divisional only exist in production database
from app.core.config import settings

_is_production = settings.environment.lower() in ("production", "prod")

if _is_production:
    from app.models.geograficos import Regional, Divisional
else:
    Regional = None  # type: ignore
    Divisional = None  # type: ignore

__all__ = [
    # Base
    "Base",
    "StatusMixin",
    "TimestampMixin",
    "UserTrackingMixin",
    # Core Entities
    "Rol",
    "Persona",
    "Usuario",
    "Oferta",
    # Reference Catalogs
    "Etapas",
    "Motivos",
    "EstatusEtapa",
    # Workflow Control
    "EtapasRol",
    "EtapasRolGenerico",
    "EtapasRolVento",
    "EtapasMotivos",
    # Audit Trails
    "OfertaBitacora",
    "BitacoraUsuarioEtapa",
    "BitacoraEstatusEtapa",
    "PersonaBitacora",
    # Documents
    "OfertaDocumentos",
    "PersonaDocumentos",
    # Complementary
    "Sucursal",
    "Distribuidor",
    "PersonaAdicionales",
    "PersonaBuro",
    "PersonaQuash",
    "PersonaCirculo",
    # Geographic Hierarchy
    "Nivel",
    "Entidad",
    "UsuarioNivel",
    "Regional",
    "Divisional",
]
