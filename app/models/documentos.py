"""
Document models.

Models for managing documents associated with offers and persons.
"""

from datetime import datetime, date
from typing import TYPE_CHECKING

from sqlalchemy import (
    Integer,
    BigInteger,
    String,
    Date,
    DateTime,
    ForeignKey,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UserTrackingMixin

if TYPE_CHECKING:
    from app.models.oferta import Oferta
    from app.models.persona import Persona


class OfertaDocumentos(Base):
    """
    Offer documents.

    Stores metadata and references to documents submitted as part of a credit offer,
    such as proof of income, identity documents, address verification, etc.
    """

    __tablename__ = "oferta_documentos"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    pk_oferta_documentos: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    # Foreign Keys
    fk_oferta: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("oferta.id_oferta", name="fk_oferta_documento"), index=True
    )

    # Document Information
    nombre_archivo: Mapped[str | None] = mapped_column(String(100))
    tipo_documento: Mapped[str | None] = mapped_column(String(100))
    fecha_creacion: Mapped[date | None] = mapped_column(Date)
    fecha_documento: Mapped[datetime | None] = mapped_column(DateTime)
    estatus: Mapped[int | None] = mapped_column(Integer)

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Document belongs to an offer
    oferta: Mapped["Oferta | None"] = relationship(
        "Oferta", back_populates="documentos", lazy="joined"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<OfertaDocumentos(id={self.pk_oferta_documentos}, "
            f"oferta_id={self.fk_oferta}, "
            f"tipo='{self.tipo_documento}', "
            f"archivo='{self.nombre_archivo}')>"
        )


class PersonaDocumentos(Base):
    """
    Person documents.

    Stores metadata and references to documents uploaded by or for a person,
    such as identity documents (INE front/back), proof of residence, etc.
    """

    __tablename__ = "persona_documentos"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    id_documento: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    # Foreign Keys
    fk_persona: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("persona.id_persona", name="fk_persona_doc"), index=True
    )
    fk_oferta: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("oferta.id_oferta", name="persona_documentos_ibfk_1"), index=True
    )

    # Document Information
    archivo_ine_frente: Mapped[str | None] = mapped_column(String(100))
    archivo_ine_reverso: Mapped[str | None] = mapped_column(String(100))
    fecha_creacion: Mapped[date | None] = mapped_column(Date)
    estatus: Mapped[int | None] = mapped_column(Integer)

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
            f"<PersonaDocumentos(id={self.id_documento}, "
            f"persona_id={self.fk_persona}, "
            f"oferta_id={self.fk_oferta}, "
            f"ine_frente='{self.archivo_ine_frente}')>"
        )
