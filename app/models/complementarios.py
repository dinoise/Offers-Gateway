"""
Complementary models.

Branch (Sucursal), Distributor (Distribuidor), and additional person-related data models.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Integer,
    BigInteger,
    String,
    DateTime,
    ForeignKey,
    Text,
    Numeric,
    Date,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, StatusMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.usuario import Usuario
    from app.models.persona import Persona


class Sucursal(Base, StatusMixin):
    """
    Branch/Office location.

    Represents physical office locations where credit operations take place.
    """

    __tablename__ = "sucursal"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    pk_sucursal: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Branch Information
    nombre_sucursal: Mapped[str | None] = mapped_column("nombre", String(80))
    codigo_sucursal: Mapped[str | None] = mapped_column("clave", String(45))
    clave_externa: Mapped[str | None] = mapped_column(String(45))

    # Foreign Keys
    fk_distribuidor: Mapped[int] = mapped_column(Integer, ForeignKey("distribuidor.pk_distribuidor"))
    fk_entidad: Mapped[int | None] = mapped_column(Integer, ForeignKey("entidad.id_entidad"))
    fk_usuario: Mapped[int | None] = mapped_column(Integer, ForeignKey("usuario.pk_usuario"))
    fk_usuario_modificacion: Mapped[int | None] = mapped_column(Integer)
    fk_cuenta: Mapped[int | None] = mapped_column(Integer)

    # Address Information
    estado: Mapped[str | None] = mapped_column(String(95))
    municipio: Mapped[str | None] = mapped_column(String(95))
    colonia: Mapped[str | None] = mapped_column(String(100))
    codigo_postal: Mapped[int | None] = mapped_column(Integer)
    calle_sucursal: Mapped[str | None] = mapped_column(String(200))
    num_interior: Mapped[str | None] = mapped_column(String(200))
    num_exterior: Mapped[str | None] = mapped_column(String(200))
    coordenadas: Mapped[str | None] = mapped_column(String(100))

    # Contact Information
    telefono_celular: Mapped[str | None] = mapped_column(String(20))

    # Metadata
    fecha_creacion: Mapped[datetime | None] = mapped_column(DateTime)
    fecha_modificacion: Mapped[datetime | None] = mapped_column(DateTime)
    datos_promotor: Mapped[int | None] = mapped_column("datosPromotor", Integer)

    # estatus from StatusMixin

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Sucursal belongs to a distribuidor
    distribuidor: Mapped["Distribuidor | None"] = relationship(
        "Distribuidor",
        foreign_keys=[fk_distribuidor],
        back_populates="sucursales",
        lazy="noload"
    )

    # One-to-Many: Branch can have multiple users assigned to it
    usuarios: Mapped[list["Usuario"]] = relationship(
        "Usuario",
        foreign_keys="Usuario.fk_sucursal",
        back_populates="sucursal",
        lazy="noload"
    )

    # Many-to-One: User who created/manages this branch
    usuario_creador: Mapped["Usuario | None"] = relationship(
        "Usuario",
        foreign_keys=[fk_usuario],
        lazy="noload"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<Sucursal(id={self.pk_sucursal}, "
            f"nombre='{self.nombre_sucursal}', "
            f"estado='{self.estado}')>"
        )


class Distribuidor(Base, StatusMixin):
    """
    Distributor/Dealer.

    Represents motorcycle distributors or dealers that provide products
    for credit applications.
    """

    __tablename__ = "distribuidor"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    pk_distribuidor: Mapped[int] = mapped_column("pk_distribuidor", Integer, primary_key=True, autoincrement=True)

    # Business Information
    nombre_distribuidor: Mapped[str | None] = mapped_column("nombre", String(250))
    clave_distribuidor: Mapped[str | None] = mapped_column("clave", String(45))

    # Foreign Keys
    fk_usuario: Mapped[int | None] = mapped_column(Integer, ForeignKey("usuario.pk_usuario"))
    fk_usuario_modificacion: Mapped[int | None] = mapped_column(Integer)

    # Metadata
    fecha_creacion: Mapped[datetime | None] = mapped_column(DateTime)
    fecha_modificacion: Mapped[datetime | None] = mapped_column(DateTime)

    # estatus from StatusMixin

    # ==================== RELATIONSHIPS ====================

    # One-to-Many: Distribuidor can have multiple sucursales
    sucursales: Mapped[list["Sucursal"]] = relationship(
        "Sucursal",
        foreign_keys="Sucursal.fk_distribuidor",
        back_populates="distribuidor",
        lazy="noload"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<Distribuidor(id={self.pk_distribuidor}, "
            f"nombre='{self.nombre_distribuidor}')>"
        )


class PersonaAdicionales(Base):
    """
    Additional person information.

    Stores supplementary data for persons such as references, address,
    employment, banking details, and other extended attributes.
    """

    __tablename__ = "persona_adicionales"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    id_adicionales: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    # Foreign Key
    fk_persona: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("persona.id_persona", name="fk_persona"),
        index=True,
    )

    # Personal Information
    nacionalidad: Mapped[str | None] = mapped_column(String(45))
    estado_civil: Mapped[str | None] = mapped_column(String(45))
    estudios: Mapped[str | None] = mapped_column(String(200))

    # References
    nombre_referencia1: Mapped[str | None] = mapped_column(String(250))
    apellido_paterno_referencia1: Mapped[str | None] = mapped_column(String(100))
    apellido_materno_referencia1: Mapped[str | None] = mapped_column(String(100))
    parentezco_referencia1: Mapped[str | None] = mapped_column(String(100))
    telefono_referencia1: Mapped[str | None] = mapped_column(String(45))

    nombre_referencia2: Mapped[str | None] = mapped_column(String(45))
    apellido_paterno_referencia2: Mapped[str | None] = mapped_column(String(100))
    apellido_materno_referencia2: Mapped[str | None] = mapped_column(String(100))
    parentezco_referencia2: Mapped[str | None] = mapped_column(String(45))
    telefono_referencia2: Mapped[str | None] = mapped_column(String(45))

    # Banking Information
    metodo_pago: Mapped[str | None] = mapped_column(String(45))
    clabe: Mapped[str | None] = mapped_column(String(45))
    banco: Mapped[str | None] = mapped_column(String(45))

    # Address Information
    pais_domicilio: Mapped[str | None] = mapped_column(String(45))
    calle: Mapped[str | None] = mapped_column(String(45))
    calle_numero_adic: Mapped[str | None] = mapped_column(String(45))
    codigo_postal_adic: Mapped[str | None] = mapped_column(String(45))
    adicionales_colonia: Mapped[str | None] = mapped_column(String(100))
    municipio_delegacion: Mapped[str | None] = mapped_column(String(150))
    entidad: Mapped[str | None] = mapped_column(String(150))
    entre_calles: Mapped[str | None] = mapped_column(String(500))
    tipo_vivienda: Mapped[str | None] = mapped_column(String(150))

    # SEPOMEX IDs
    id_sepomex_estado_adicionales: Mapped[int | None] = mapped_column(Integer)
    id_sepomex_municipio_adicionales: Mapped[int | None] = mapped_column(Integer)
    id_sepomex_colonia_adicionales: Mapped[int | None] = mapped_column(Integer)

    # Employment Information
    ocupacion: Mapped[str | None] = mapped_column(String(150))
    empresa: Mapped[str | None] = mapped_column(String(100))
    puesto: Mapped[str | None] = mapped_column(String(100))
    telefono_empresa: Mapped[str | None] = mapped_column(String(150))
    tipo_colocacion: Mapped[str | None] = mapped_column(String(150))

    # Status
    estatus: Mapped[int | None] = mapped_column(Integer)

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Additional info belongs to a person
    persona: Mapped["Persona | None"] = relationship(
        "Persona", back_populates="adicionales", lazy="noload"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<PersonaAdicionales(id={self.id_adicionales}, "
            f"persona_id={self.fk_persona}, "
            f"ocupacion='{self.ocupacion}')>"
        )


class PersonaBuro(Base):
    """
    Person credit bureau data (Buro de Credito).

    Stores credit bureau inquiry results and credit history information
    from Mexico's primary credit bureau (Buro de Credito).
    """

    __tablename__ = "persona_buro"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    pk_buro: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Key
    fk_persona: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("persona.id_persona", name="fk_persona_buro_persona1"),
        index=True,
        unique=True,
    )

    # Buro Information
    id_unykoo: Mapped[str | None] = mapped_column(String(55))
    fecha_consulta: Mapped[Date | None] = mapped_column(Date)
    respuesta_buro: Mapped[str | None] = mapped_column(String(200))
    codigo_respuesta: Mapped[str | None] = mapped_column(String(45))
    bc_score: Mapped[str | None] = mapped_column(String(45))
    ingreso_mensual: Mapped[str | None] = mapped_column(String(45))
    respuesta_json: Mapped[str | None] = mapped_column(Text)  # JSON type stored as text
    estatus: Mapped[str | None] = mapped_column(String(45))

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Bureau data belongs to a person (One-to-One enforced by UNIQUE constraint)
    persona: Mapped["Persona | None"] = relationship(
        "Persona", back_populates="buro", lazy="noload"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<PersonaBuro(pk={self.pk_buro}, "
            f"persona_id={self.fk_persona}, "
            f"score='{self.bc_score}')>"
        )


class PersonaQuash(Base):
    """
    Person Quash scoring data.

    Stores alternative credit scoring and risk assessment data from
    the Quash risk scoring service.
    """

    __tablename__ = "persona_quash"
    __table_args__ = {"mysql_charset": "latin1"}

    # Primary Key
    id_persona_quash: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Key
    fk_persona: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("persona.id_persona", name="persona_quash_ibfk_1"),
        index=True,
    )

    # Quash Information
    fecha_consulta: Mapped[datetime | None] = mapped_column(DateTime)
    applicant_id: Mapped[str | None] = mapped_column(String(255))
    approval_score: Mapped[str | None] = mapped_column(String(30))
    rescue_segment: Mapped[str | None] = mapped_column(String(100))
    reglas: Mapped[str | None] = mapped_column(String(100))
    info_obs: Mapped[str | None] = mapped_column(String(100))
    label: Mapped[str | None] = mapped_column(String(100))
    edad_rule: Mapped[str | None] = mapped_column(String(100))
    score_rule: Mapped[str | None] = mapped_column(String(100))
    mops_rule: Mapped[str | None] = mapped_column(String(100))
    estatus: Mapped[int | None] = mapped_column(Integer)

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Quash data belongs to a person
    persona: Mapped["Persona | None"] = relationship(
        "Persona", back_populates="quash", lazy="noload"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<PersonaQuash(id={self.id_persona_quash}, "
            f"persona_id={self.fk_persona}, "
            f"score='{self.approval_score}')>"
        )


class PersonaCirculo(Base):
    """
    Person Círculo de Crédito scoring data.

    Stores credit scoring and alternative credit history data from
    Mexico's Círculo de Crédito service.
    """

    __tablename__ = "persona_circulo"
    __table_args__ = {"mysql_charset": "latin1"}

    # Primary Key
    id_persona_circulo: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True
    )

    # Foreign Key
    fk_persona: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("persona.id_persona", name="persona_circulo_ibfk_1"),
        index=True,
    )

    # Círculo Information
    fecha_consulta: Mapped[datetime | None] = mapped_column(DateTime)
    respuesta_json: Mapped[str | None] = mapped_column(Text)  # JSON type stored as text
    id_unykoo: Mapped[str | None] = mapped_column(String(50))
    estatus: Mapped[int | None] = mapped_column(Integer)

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Círculo data belongs to a person
    persona: Mapped["Persona | None"] = relationship(
        "Persona", back_populates="circulo", lazy="noload"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<PersonaCirculo(id={self.id_persona_circulo}, "
            f"persona_id={self.fk_persona}, "
            f"unykoo='{self.id_unykoo}')>"
        )
