"""
Persona models.

Models related to person (customer/client) information.
"""

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Column, Integer, String, Date
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, StatusMixin

if TYPE_CHECKING:
    from app.models.oferta import Oferta
    from app.models.complementarios import (
        PersonaAdicionales,
        PersonaBuro,
        PersonaCirculo,
        PersonaQuash,
    )
    from app.models.documentos import PersonaDocumentos
    from app.models.bitacoras import PersonaBitacora


class Persona(Base, StatusMixin):
    """
    Person (Customer/Client) information.

    Stores personal identification and contact information for customers
    applying for credit.
    """

    __tablename__ = "persona"

    # Primary Key
    id_persona: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True
    )

    # Personal Information
    primer_nombre: Mapped[str | None] = mapped_column(String(255))
    segundo_nombre: Mapped[str | None] = mapped_column(String(255))
    apellido_paterno: Mapped[str | None] = mapped_column(String(255))
    apellido_materno: Mapped[str | None] = mapped_column(String(255))
    sexo: Mapped[str | None] = mapped_column(String(45))
    fecha_nacimiento: Mapped[str | None] = mapped_column(String(45))
    edad: Mapped[int | None] = mapped_column(Integer)

    # Official IDs
    curp: Mapped[str | None] = mapped_column(String(45))
    rfc: Mapped[str | None] = mapped_column(String(255))
    clave_elector: Mapped[str | None] = mapped_column("claveElector", String(45))
    cic: Mapped[str | None] = mapped_column(String(45))
    ocr: Mapped[str | None] = mapped_column(String(45))

    # INE/IFE Details
    sub_tipo: Mapped[str | None] = mapped_column("subTipo", String(45))
    vigencia: Mapped[str | None] = mapped_column(String(45))
    emision: Mapped[str | None] = mapped_column(String(45))
    codigo_validacion: Mapped[str | None] = mapped_column("codigoValidacion", String(45))
    qr: Mapped[str | None] = mapped_column(String(500))

    # Contact Information
    email: Mapped[str | None] = mapped_column(String(255))
    telefono_celular: Mapped[str | None] = mapped_column(String(255))

    # Address Information
    direccion: Mapped[str | None] = mapped_column(String(255))
    calle_numero: Mapped[str | None] = mapped_column(String(45))
    colonia: Mapped[str | None] = mapped_column(String(150))
    ciudad: Mapped[str | None] = mapped_column(String(150))
    estado: Mapped[str | None] = mapped_column(String(100))
    codigo_postal: Mapped[str | None] = mapped_column(String(255))

    # SEPOMEX IDs (address standardization)
    id_sepomex_estado: Mapped[int | None] = mapped_column(Integer)
    id_sepomex_municipio: Mapped[int | None] = mapped_column(Integer)
    id_sepomex_colonia: Mapped[int | None] = mapped_column(Integer)

    # Credit Bureau Fields
    bc_cc_importe: Mapped[str | None] = mapped_column(String(255))
    bc_pf_caso_ficticio: Mapped[str | None] = mapped_column(String(255))

    # External IDs
    id_unykoo: Mapped[str | None] = mapped_column("idUnykoo", String(45))

    # Metadata
    fecha_registro: Mapped[date | None] = mapped_column(Date)
    # estatus from StatusMixin

    # ==================== RELATIONSHIPS ====================

    # One-to-Many: Person can have multiple offers
    ofertas: Mapped[list["Oferta"]] = relationship(
        "Oferta", back_populates="persona", lazy="noload"
    )

    # One-to-Many: Additional information (can have multiple records)
    adicionales: Mapped[list["PersonaAdicionales"]] = relationship(
        "PersonaAdicionales", back_populates="persona", lazy="noload"
    )

    # One-to-One: Buro de Crédito (has UNIQUE constraint on fk_persona)
    buro: Mapped["PersonaBuro | None"] = relationship(
        "PersonaBuro", back_populates="persona", uselist=False, lazy="noload"
    )

    # One-to-Many: Quash scoring (can have multiple inquiries)
    quash: Mapped[list["PersonaQuash"]] = relationship(
        "PersonaQuash", back_populates="persona", lazy="noload"
    )

    # One-to-Many: Círculo de Crédito (can have multiple inquiries)
    circulo: Mapped[list["PersonaCirculo"]] = relationship(
        "PersonaCirculo", back_populates="persona", lazy="noload"
    )

    # One-to-Many: Documents
    documentos: Mapped[list["PersonaDocumentos"]] = relationship(
        "PersonaDocumentos", back_populates="persona", lazy="noload"
    )

    # One-to-Many: Audit log
    bitacora: Mapped[list["PersonaBitacora"]] = relationship(
        "PersonaBitacora", back_populates="persona", lazy="noload"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<Persona(id={self.id_persona}, "
            f"nombre='{self.primer_nombre} {self.apellido_paterno}', "
            f"curp='{self.curp}')>"
        )
