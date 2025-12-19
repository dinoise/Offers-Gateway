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

    # One-to-Many: Branch can have multiple users assigned to it
    usuarios: Mapped[list["Usuario"]] = relationship(
        "Usuario",
        foreign_keys="Usuario.fk_sucursal",
        back_populates="sucursal",
        lazy="selectin"
    )

    # Many-to-One: User who created/manages this branch
    usuario_creador: Mapped["Usuario | None"] = relationship(
        "Usuario",
        foreign_keys=[fk_usuario],
        lazy="selectin"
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

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<Distribuidor(id={self.id_distribuidor}, "
            f"nombre='{self.nombre_distribuidor}', "
            f"rfc='{self.rfc}')>"
        )


class PersonaAdicionales(Base, TimestampMixin):
    """
    Additional person information.

    Stores supplementary data for persons such as employment details,
    family information, and other extended attributes.
    """

    __tablename__ = "persona_adicionales"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    id_persona_adicional: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    # Foreign Key
    fk_persona: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("persona.id_persona", name="persona_adicionales_ibfk_1"),
        index=True,
        unique=True,
    )

    # Employment Information
    ocupacion: Mapped[str | None] = mapped_column(String(100))
    sector_economico: Mapped[str | None] = mapped_column(String(100))
    empresa: Mapped[str | None] = mapped_column(String(255))
    tiempo_experiencia: Mapped[int | None] = mapped_column(Integer)  # In months
    puesto: Mapped[str | None] = mapped_column(String(150))

    # Financial Information
    ingreso_mensual_adicional: Mapped[Numeric | None] = mapped_column(Numeric(12, 2))
    patrimonio_neto: Mapped[Numeric | None] = mapped_column(Numeric(12, 2))

    # Family Information
    estado_civil: Mapped[str | None] = mapped_column(String(45))
    numero_dependientes: Mapped[int | None] = mapped_column(Integer)
    personas_a_cargo: Mapped[str | None] = mapped_column(Text)

    # Additional Details
    referencias_personales: Mapped[str | None] = mapped_column(Text)
    observaciones: Mapped[str | None] = mapped_column(Text)

    # ==================== RELATIONSHIPS ====================

    # One-to-One: Additional info belongs to a person
    persona: Mapped["Persona | None"] = relationship(
        "Persona", back_populates="adicionales", uselist=False, lazy="joined"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<PersonaAdicionales(id={self.id_persona_adicional}, "
            f"persona_id={self.fk_persona}, "
            f"ocupacion='{self.ocupacion}')>"
        )


class PersonaBuro(Base, TimestampMixin):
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
    fk_persona: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("persona.id_persona", name="persona_buro_ibfk_1"),
        index=True,
        unique=True,
    )

    # Inquiry Information
    fecha_consulta: Mapped[datetime | None] = mapped_column(DateTime)
    respuesta_buro: Mapped[str | None] = mapped_column(Text)
    codigo_respuesta: Mapped[str | None] = mapped_column(String(45))

    # Credit Score & Rating
    score: Mapped[int | None] = mapped_column(Integer)
    calificacion: Mapped[str | None] = mapped_column(String(45))

    # Credit History
    numero_creditos_activos: Mapped[int | None] = mapped_column(Integer)
    numero_creditos_vencidos: Mapped[int | None] = mapped_column(Integer)
    credito_maximo: Mapped[Numeric | None] = mapped_column(Numeric(12, 2))
    credito_vigente: Mapped[Numeric | None] = mapped_column(Numeric(12, 2))
    saldo_vencido: Mapped[Numeric | None] = mapped_column(Numeric(12, 2))

    # PEP (Persona Expuesta Políticamente)
    es_pep: Mapped[int | None] = mapped_column(Integer)

    # Additional Flags
    pf_s2: Mapped[int | None] = mapped_column(Integer)
    pf_caso_ficticio: Mapped[str | None] = mapped_column(String(255))

    # ==================== RELATIONSHIPS ====================

    # One-to-One: Bureau data belongs to a person
    persona: Mapped["Persona | None"] = relationship(
        "Persona", back_populates="buro", uselist=False, lazy="joined"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<PersonaBuro(pk={self.pk_buro}, "
            f"persona_id={self.fk_persona}, "
            f"score={self.score}, "
            f"calificacion='{self.calificacion}')>"
        )


class PersonaQuash(Base, TimestampMixin):
    """
    Person Quash scoring data.

    Stores alternative credit scoring and risk assessment data from
    the Quash risk scoring service.
    """

    __tablename__ = "persona_quash"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    id_persona_quash: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Key
    fk_persona: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("persona.id_persona", name="persona_quash_ibfk_1"),
        index=True,
        unique=True,
    )

    # Inquiry Information
    fecha_consulta: Mapped[datetime | None] = mapped_column(DateTime)
    respuesta_quash: Mapped[str | None] = mapped_column(Text)
    codigo_respuesta: Mapped[str | None] = mapped_column(String(45))

    # Quash Scoring
    score_quash: Mapped[int | None] = mapped_column(Integer)
    calificacion_riesgo: Mapped[str | None] = mapped_column(String(45))
    probabilidad_fraude: Mapped[Numeric | None] = mapped_column(Numeric(5, 2))

    # Risk Assessment
    linea_credito_recomendada: Mapped[Numeric | None] = mapped_column(Numeric(12, 2))
    plazo_recomendado: Mapped[int | None] = mapped_column(Integer)
    tasa_recomendada: Mapped[Numeric | None] = mapped_column(Numeric(5, 2))

    # Additional Information
    comentarios_quash: Mapped[str | None] = mapped_column(Text)

    # ==================== RELATIONSHIPS ====================

    # One-to-One: Quash data belongs to a person
    persona: Mapped["Persona | None"] = relationship(
        "Persona", back_populates="quash", uselist=False, lazy="joined"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<PersonaQuash(id={self.id_persona_quash}, "
            f"persona_id={self.fk_persona}, "
            f"score={self.score_quash}, "
            f"riesgo='{self.calificacion_riesgo}')>"
        )


class PersonaCirculo(Base, TimestampMixin):
    """
    Person Círculo de Crédito scoring data.

    Stores credit scoring and alternative credit history data from
    Mexico's Círculo de Crédito service.
    """

    __tablename__ = "persona_circulo"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    id_persona_circulo: Mapped[BigInteger] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True
    )

    # Foreign Key
    fk_persona: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("persona.id_persona", name="persona_circulo_ibfk_1"),
        index=True,
        unique=True,
    )

    # Inquiry Information
    fecha_consulta: Mapped[datetime | None] = mapped_column(DateTime)
    respuesta_circulo: Mapped[str | None] = mapped_column(Text)
    codigo_respuesta: Mapped[str | None] = mapped_column(String(45))

    # Credit Scoring
    score_circulo: Mapped[int | None] = mapped_column(Integer)
    calificacion: Mapped[str | None] = mapped_column(String(45))

    # Credit History
    numero_cuentas_activas: Mapped[int | None] = mapped_column(Integer)
    numero_cuentas_vencidas: Mapped[int | None] = mapped_column(Integer)
    saldo_total: Mapped[Numeric | None] = mapped_column(Numeric(12, 2))
    saldo_vencido: Mapped[Numeric | None] = mapped_column(Numeric(12, 2))

    # Payment Pattern
    dias_atraso_maximo: Mapped[int | None] = mapped_column(Integer)
    promedio_dias_pago: Mapped[int | None] = mapped_column(Integer)

    # Additional Information
    comentarios_circulo: Mapped[str | None] = mapped_column(Text)

    # ==================== RELATIONSHIPS ====================

    # One-to-One: Círculo data belongs to a person
    persona: Mapped["Persona | None"] = relationship(
        "Persona", back_populates="circulo", uselist=False, lazy="joined"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<PersonaCirculo(id={self.id_persona_circulo}, "
            f"persona_id={self.fk_persona}, "
            f"score={self.score_circulo}, "
            f"calificacion='{self.calificacion}')>"
        )
