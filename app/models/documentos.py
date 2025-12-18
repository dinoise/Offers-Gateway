"""
Document models.

Models for managing documents associated with offers and persons.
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
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UserTrackingMixin

if TYPE_CHECKING:
    from app.models.oferta import Oferta
    from app.models.persona import Persona


class OfertaDocumentos(Base, TimestampMixin, UserTrackingMixin):
    """
    Offer documents.

    Stores metadata and references to documents submitted as part of a credit offer,
    such as proof of income, identity documents, address verification, etc.
    """

    __tablename__ = "oferta_documentos"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    id_oferta_documento: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    # Foreign Keys
    fk_oferta: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("oferta.id_oferta", name="oferta_documentos_ibfk_1"), index=True
    )

    # Document Information
    tipo_documento: Mapped[str | None] = mapped_column(String(100))
    nombre_documento: Mapped[str | None] = mapped_column(String(255))
    ruta_archivo: Mapped[str | None] = mapped_column(String(500))
    nombre_archivo: Mapped[str | None] = mapped_column(String(255))
    extension: Mapped[str | None] = mapped_column(String(20))
    tamanio_bytes: Mapped[int | None] = mapped_column(Integer)

    # Document Metadata
    fecha_carga: Mapped[datetime | None] = mapped_column(DateTime)
    fecha_vencimiento: Mapped[datetime | None] = mapped_column(DateTime)
    descripcion: Mapped[str | None] = mapped_column(Text)

    # Document Status
    estatus: Mapped[str | None] = mapped_column(String(45))  # ACTIVE, INACTIVE, REJECTED, PENDING_REVIEW
    comentarios: Mapped[str | None] = mapped_column(Text)

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Document belongs to an offer
    oferta: Mapped["Oferta | None"] = relationship(
        "Oferta", back_populates="documentos", lazy="joined"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<OfertaDocumentos(id={self.id_oferta_documento}, "
            f"oferta_id={self.fk_oferta}, "
            f"tipo='{self.tipo_documento}', "
            f"archivo='{self.nombre_archivo}')>"
        )


class PersonaDocumentos(Base, TimestampMixin, UserTrackingMixin):
    """
    Person documents.

    Stores metadata and references to documents uploaded by or for a person,
    such as identity documents, proof of residence, income verification,
    credit bureau reports, etc.
    """

    __tablename__ = "persona_documentos"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    id_persona_documento: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    # Foreign Keys
    fk_persona: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("persona.id_persona", name="persona_documentos_ibfk_1"), index=True
    )
    fk_oferta: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("oferta.id_oferta", name="persona_documentos_ibfk_2"), index=True
    )

    # Document Information
    tipo_documento: Mapped[str | None] = mapped_column(String(100))
    nombre_documento: Mapped[str | None] = mapped_column(String(255))
    ruta_archivo: Mapped[str | None] = mapped_column(String(500))
    nombre_archivo: Mapped[str | None] = mapped_column(String(255))
    extension: Mapped[str | None] = mapped_column(String(20))
    tamanio_bytes: Mapped[int | None] = mapped_column(Integer)

    # Document Metadata
    fecha_carga: Mapped[datetime | None] = mapped_column(DateTime)
    fecha_vencimiento: Mapped[datetime | None] = mapped_column(DateTime)
    descripcion: Mapped[str | None] = mapped_column(Text)

    # Document Status
    estatus: Mapped[str | None] = mapped_column(String(45))  # ACTIVE, INACTIVE, REJECTED, PENDING_REVIEW
    comentarios: Mapped[str | None] = mapped_column(Text)

    # OCR and Validation
    ocr_resultado: Mapped[str | None] = mapped_column(Text)
    validacion_resultado: Mapped[str | None] = mapped_column(Text)

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Document belongs to a person
    persona: Mapped["Persona | None"] = relationship(
        "Persona", back_populates="documentos", lazy="joined"
    )

    # Many-to-One: Document may be linked to an offer
    oferta: Mapped["Oferta | None"] = relationship(
        "Oferta", back_populates="persona_documentos", lazy="joined"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<PersonaDocumentos(id={self.id_persona_documento}, "
            f"persona_id={self.fk_persona}, "
            f"tipo='{self.tipo_documento}', "
            f"archivo='{self.nombre_archivo}')>"
        )
