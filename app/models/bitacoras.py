"""
Audit trail (Bitacoras) models.

Models for tracking changes and workflow state transitions across offers, persons, and stages.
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
    from app.models.usuario import Usuario
    from app.models.catalogos import Etapas


class OfertaBitacora(Base, TimestampMixin, UserTrackingMixin):
    """
    Offer audit log.

    Tracks all changes to offers, including stage transitions, status changes,
    financial updates, and other modifications made throughout the credit lifecycle.
    """

    __tablename__ = "oferta_bitacora"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    id_oferta_bitacora: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    # Foreign Keys
    fk_oferta: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("oferta.id_oferta", name="oferta_bitacora_ibfk_1"), index=True
    )
    fk_usuario: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("usuario.pk_usuario", name="oferta_bitacora_ibfk_2"), index=True
    )

    # Change Information
    etapa_anterior: Mapped[str | None] = mapped_column(String(100))
    etapa_nueva: Mapped[str | None] = mapped_column(String(100))
    estatus_anterior: Mapped[str | None] = mapped_column(String(45))
    estatus_nuevo: Mapped[str | None] = mapped_column(String(45))
    motivo: Mapped[str | None] = mapped_column(String(255))

    # Detailed Change Log
    campo_modificado: Mapped[str | None] = mapped_column(String(100))
    valor_anterior: Mapped[str | None] = mapped_column(Text)
    valor_nuevo: Mapped[str | None] = mapped_column(Text)
    descripcion: Mapped[str | None] = mapped_column(Text)

    # Metadata
    fecha_creacion: Mapped[datetime | None] = mapped_column(DateTime, default=datetime.now)

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Bitacora belongs to an offer
    oferta: Mapped["Oferta | None"] = relationship(
        "Oferta", back_populates="bitacora", lazy="joined"
    )

    # Many-to-One: Bitacora created by a user
    usuario: Mapped["Usuario | None"] = relationship(
        "Usuario", back_populates="oferta_bitacoras", lazy="joined"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<OfertaBitacora(id={self.id_oferta_bitacora}, "
            f"oferta_id={self.fk_oferta}, "
            f"etapa='{self.etapa_nueva}', "
            f"fecha='{self.fecha_creacion}')>"
        )


class BitacoraUsuarioEtapa(Base, TimestampMixin):
    """
    User-stage assignment audit log.

    Tracks assignments of users to stages/tasks, including who is responsible
    and who is executing the work on each stage of an offer.
    """

    __tablename__ = "bitacora_usuario_etapa"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    id_bitacora_usuario_etapa: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    # Foreign Keys
    fk_oferta: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("oferta.id_oferta", name="bitacora_usuario_etapa_ibfk_1"), index=True
    )
    fk_etapa: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("etapas.id_etapa", name="bitacora_usuario_etapa_ibfk_2"), index=True
    )
    fk_usuario: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("usuario.pk_usuario", name="bitacora_usuario_etapa_ibfk_3"),
        index=True,
    )
    fk_usuario_etapa: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("usuario.pk_usuario", name="bitacora_usuario_etapa_ibfk_4"),
        index=True,
    )

    # Assignment Information
    fecha_asignacion: Mapped[datetime | None] = mapped_column(DateTime)
    fecha_inicio: Mapped[datetime | None] = mapped_column(DateTime)
    fecha_fin: Mapped[datetime | None] = mapped_column(DateTime)
    estatus: Mapped[str | None] = mapped_column(String(45))
    observaciones: Mapped[str | None] = mapped_column(Text)

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Assignment belongs to an offer
    oferta: Mapped["Oferta | None"] = relationship(
        "Oferta", back_populates="bitacora_usuario_etapa", lazy="joined"
    )

    # Many-to-One: Assignment is for a stage
    etapa: Mapped["Etapas | None"] = relationship("Etapas", lazy="joined")

    # Many-to-One: Executor user
    usuario_ejecutor: Mapped["Usuario | None"] = relationship(
        "Usuario",
        foreign_keys=[fk_usuario],
        back_populates="bitacora_usuario_etapa_ejecutor",
        lazy="joined",
    )

    # Many-to-One: Responsible user
    usuario_responsable: Mapped["Usuario | None"] = relationship(
        "Usuario",
        foreign_keys=[fk_usuario_etapa],
        back_populates="bitacora_usuario_etapa_responsable",
        lazy="joined",
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<BitacoraUsuarioEtapa(id={self.id_bitacora_usuario_etapa}, "
            f"oferta_id={self.fk_oferta}, "
            f"etapa_id={self.fk_etapa}, "
            f"estatus='{self.estatus}')>"
        )


class BitacoraEstatusEtapa(Base, TimestampMixin):
    """
    Stage status change audit log.

    Tracks when stage status changes occur (e.g., from "Pending" to "In Progress" to "Completed"),
    including timestamps and the user responsible for the change.
    """

    __tablename__ = "bitacora_estatus_etapa"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    id_bitacora_estatus_etapa: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    # Foreign Keys
    fk_oferta: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("oferta.id_oferta", name="bitacora_estatus_etapa_ibfk_1"),
        index=True,
    )
    fk_etapa: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("etapas.id_etapa", name="bitacora_estatus_etapa_ibfk_2"),
        index=True,
    )
    fk_usuario: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("usuario.pk_usuario", name="bitacora_estatus_etapa_ibfk_3"),
        index=True,
    )

    # Status Change Information
    estatus_anterior: Mapped[str | None] = mapped_column(String(45))
    estatus_nuevo: Mapped[str | None] = mapped_column(String(45))
    fecha_cambio: Mapped[datetime | None] = mapped_column(DateTime)
    razon_cambio: Mapped[str | None] = mapped_column(Text)
    observaciones: Mapped[str | None] = mapped_column(Text)

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Status change belongs to an offer
    oferta: Mapped["Oferta | None"] = relationship("Oferta", lazy="joined")

    # Many-to-One: Status change is for a stage
    etapa: Mapped["Etapas | None"] = relationship("Etapas", lazy="joined")

    # Many-to-One: Status change made by a user
    usuario: Mapped["Usuario | None"] = relationship(
        "Usuario", back_populates="bitacora_estatus_etapa", lazy="joined"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<BitacoraEstatusEtapa(id={self.id_bitacora_estatus_etapa}, "
            f"oferta_id={self.fk_oferta}, "
            f"etapa_id={self.fk_etapa}, "
            f"cambio='{self.estatus_anterior}' -> '{self.estatus_nuevo}')>"
        )


class PersonaBitacora(Base, TimestampMixin, UserTrackingMixin):
    """
    Person audit log.

    Tracks all changes to person records, including personal information updates,
    document changes, and other modifications made throughout the application lifecycle.
    """

    __tablename__ = "persona_bitacora"
    __table_args__ = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}

    # Primary Key
    id_persona_bitacora: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True
    )

    # Foreign Keys
    fk_persona: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("persona.id_persona", name="persona_bitacora_ibfk_1"), index=True
    )
    fk_usuario: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("usuario.pk_usuario", name="persona_bitacora_ibfk_2"), index=True
    )

    # Change Information
    campo_modificado: Mapped[str | None] = mapped_column(String(100))
    valor_anterior: Mapped[str | None] = mapped_column(Text)
    valor_nuevo: Mapped[str | None] = mapped_column(Text)
    descripcion: Mapped[str | None] = mapped_column(Text)

    # Change Type
    tipo_cambio: Mapped[str | None] = mapped_column(String(45))  # INSERT, UPDATE, DELETE

    # Metadata
    fecha_creacion: Mapped[datetime | None] = mapped_column(DateTime, default=datetime.now)

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Bitacora belongs to a person
    persona: Mapped["Persona | None"] = relationship(
        "Persona", back_populates="bitacora", lazy="joined"
    )

    # Many-to-One: Bitacora created by a user
    usuario: Mapped["Usuario | None"] = relationship(
        "Usuario", back_populates="persona_bitacoras", lazy="joined"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<PersonaBitacora(id={self.id_persona_bitacora}, "
            f"persona_id={self.fk_persona}, "
            f"campo='{self.campo_modificado}', "
            f"fecha='{self.fecha_creacion}')>"
        )
