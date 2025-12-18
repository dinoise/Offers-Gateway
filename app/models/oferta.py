"""
Oferta (Offer) model.

Credit offer/application management.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Integer,
    BigInteger,
    String,
    Numeric,
    Date,
    DateTime,
    ForeignKey,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.persona import Persona
    from app.models.usuario import Usuario
    from app.models.bitacoras import OfertaBitacora, BitacoraUsuarioEtapa
    from app.models.documentos import OfertaDocumentos, PersonaDocumentos


class Oferta(Base):
    """
    Credit offer/application.

    Represents a credit application submitted by a customer, tracking
    the entire lifecycle from initial submission through approval/rejection.
    """

    __tablename__ = "oferta"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    id_oferta: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # ==================== CORE FIELDS ====================

    # Stage & Status
    etapa: Mapped[str | None] = mapped_column(String(100), index=True)
    estatus: Mapped[str | None] = mapped_column(String(45))

    # Foreign Keys
    fk_persona: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("persona.id_persona", name="fk_persona_oferta"), index=True
    )
    fk_usuario_creacion: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("usuario.pk_usuario", name="fk_usuario_creacion"), index=True
    )

    # Timestamps
    fecha_hora: Mapped[datetime | None] = mapped_column(DateTime)
    fecha_apertura: Mapped[date | None] = mapped_column(Date)
    fecha_primer_pago: Mapped[date | None] = mapped_column(Date)
    fecha_vigencia: Mapped[date | None] = mapped_column(Date)
    fecha_buro: Mapped[datetime | None] = mapped_column(DateTime)

    # ==================== MOTORCYCLE INFORMATION ====================

    numero_promotor: Mapped[str | None] = mapped_column(String(45))
    modelo_moto: Mapped[str | None] = mapped_column(String(600))
    marca_moto: Mapped[str | None] = mapped_column(String(250))
    precio_moto: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    # ==================== FINANCIAL INFORMATION ====================

    # Amounts
    enganche: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    enganche_declarado: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    monto_financiar: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    oferta: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    # Income
    ingreso_mensual: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    ingreso_mensual_declarado: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    # Payment capacity
    capacidad_pago: Mapped[int | None] = mapped_column(Integer)
    capacidad_calculada: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    # Terms
    semanas: Mapped[int | None] = mapped_column(Integer)
    tasa_interes: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    cat: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    # ==================== CREDIT BUREAU & SCORING ====================

    bc_score: Mapped[int | None] = mapped_column(Integer)
    respuesta_buro: Mapped[str | None] = mapped_column(String(200))

    # Foreign Keys to scoring tables
    fk_buro: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("persona_buro.pk_buro", name="oferta_ibfk_1"), index=True
    )
    fk_quash: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("persona_quash.id_persona_quash", name="oferta_ibfk_2"),
        index=True,
    )
    fk_circulo: Mapped[int | None] = mapped_column(BigInteger)

    # Scoring flags
    pf_s2: Mapped[int | None] = mapped_column(Integer)

    # ==================== FUNDING & PAYMENT ====================

    tipo_fondeo: Mapped[str | None] = mapped_column(String(100))
    razon_social: Mapped[str | None] = mapped_column(String(300))
    fondeo: Mapped[int | None] = mapped_column(Integer)
    referencia_stp: Mapped[str | None] = mapped_column(String(100))
    numero_credito: Mapped[int | None] = mapped_column(Integer)
    numero_credito_BORRAR: Mapped[int | None] = mapped_column(Integer)

    # ==================== DOCUMENTS (Legacy fields - now in persona_documentos) ====================

    archivo_ine_frente: Mapped[str | None] = mapped_column(String(100))
    archivo_ine_reverso: Mapped[str | None] = mapped_column(String(100))
    archivo_voucher: Mapped[str | None] = mapped_column(String(100))

    # ==================== EXTERNAL IDS ====================

    id_unykoo: Mapped[str | None] = mapped_column(String(45))
    id_flujo: Mapped[int | None] = mapped_column("idFlujo", Integer)

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Offer belongs to a person
    persona: Mapped["Persona | None"] = relationship(
        "Persona", back_populates="ofertas", lazy="joined"
    )

    # Many-to-One: Offer created by a user
    usuario_creacion: Mapped["Usuario | None"] = relationship(
        "Usuario",
        foreign_keys=[fk_usuario_creacion],
        back_populates="ofertas_creadas",
        lazy="joined",
    )

    # One-to-Many: Audit log entries for this offer
    bitacora: Mapped[list["OfertaBitacora"]] = relationship(
        "OfertaBitacora", back_populates="oferta", lazy="selectin"
    )

    # One-to-Many: Documents associated with this offer
    documentos: Mapped[list["OfertaDocumentos"]] = relationship(
        "OfertaDocumentos", back_populates="oferta", lazy="selectin"
    )

    # One-to-Many: User-stage assignments
    bitacora_usuario_etapa: Mapped[list["BitacoraUsuarioEtapa"]] = relationship(
        "BitacoraUsuarioEtapa", back_populates="oferta", lazy="selectin"
    )

    # One-to-Many: Person documents linked to this offer
    persona_documentos: Mapped[list["PersonaDocumentos"]] = relationship(
        "PersonaDocumentos", back_populates="oferta", lazy="selectin"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<Oferta(id={self.id_oferta}, "
            f"etapa='{self.etapa}', "
            f"estatus='{self.estatus}', "
            f"persona_id={self.fk_persona})>"
        )

    @property
    def monto_total(self) -> Decimal | None:
        """Total amount including down payment."""
        if self.precio_moto:
            return self.precio_moto
        return None

    @property
    def pago_inicial(self) -> Decimal | None:
        """Down payment amount (enganche)."""
        return self.enganche or self.enganche_declarado
