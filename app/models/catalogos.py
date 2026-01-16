"""
Catalog models.

Etapas, Motivos, and EstatusEtapa catalogs for workflow management.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Integer, String, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, StatusMixin
from app.core.config import settings

# EtapasRolGenerico, EtapasRolVento and mascara column only exist in development database
_is_production = settings.environment.lower() in ("production", "prod")

if TYPE_CHECKING:
    from app.models.etapas_control import EtapasRol, EtapasRolGenerico, EtapasRolVento
    from app.models.etapas_control import EtapasMotivos


class Etapas(Base, StatusMixin):
    """
    Credit workflow stages catalog.

    Defines the stages that an offer goes through in the credit
    approval workflow (e.g., "Captura", "Análisis", "Fondeo").
    """

    __tablename__ = "etapas"
    __table_args__ = {"mysql_charset": "latin1"}

    # Primary Key
    id_etapa: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Stage Information
    etapa: Mapped[str | None] = mapped_column(String(100))
    descripcion: Mapped[str | None] = mapped_column(String(120))
    # mascara only exists in development database (added after end of class)

    # Configuration
    oficial: Mapped[int | None] = mapped_column(Integer)
    orden: Mapped[int | None] = mapped_column(Integer)
    totales: Mapped[int | None] = mapped_column(Integer)

    # estatus from StatusMixin (NOT NULL)

    # ==================== RELATIONSHIPS ====================

    # Workflow transitions
    etapas_rol_origen: Mapped[list["EtapasRol"]] = relationship(
        "EtapasRol",
        foreign_keys="EtapasRol.fk_etapa",
        back_populates="etapa_origen",
        lazy="selectin",
    )

    etapas_rol_destino: Mapped[list["EtapasRol"]] = relationship(
        "EtapasRol",
        foreign_keys="EtapasRol.fk_etapa_relacion",
        back_populates="etapa_destino",
        lazy="selectin",
    )

    # Valid motives for this stage
    etapas_motivos: Mapped[list["EtapasMotivos"]] = relationship(
        "EtapasMotivos", back_populates="etapa", lazy="selectin"
    )

    def __repr__(self) -> str:
        """String representation."""
        return f"<Etapas(id={self.id_etapa}, etapa='{self.etapa}', orden={self.orden})>"


# Development-only columns and relationships
if not _is_production:
    # mascara column only exists in development
    Etapas.mascara = mapped_column(String(120))

    # EtapasRolGenerico relationships only in development
    Etapas.etapas_rol_generico_origen = relationship(
        "EtapasRolGenerico",
        foreign_keys="EtapasRolGenerico.fk_etapa",
        back_populates="etapa_origen",
        lazy="selectin",
    )
    Etapas.etapas_rol_generico_destino = relationship(
        "EtapasRolGenerico",
        foreign_keys="EtapasRolGenerico.fk_etapa_relacion",
        back_populates="etapa_destino",
        lazy="selectin",
    )

    # EtapasRolVento relationships only in development
    Etapas.etapas_rol_vento_origen = relationship(
        "EtapasRolVento",
        foreign_keys="EtapasRolVento.fk_etapa",
        back_populates="etapa_origen",
        lazy="selectin",
    )
    Etapas.etapas_rol_vento_destino = relationship(
        "EtapasRolVento",
        foreign_keys="EtapasRolVento.fk_etapa_relacion",
        back_populates="etapa_destino",
        lazy="selectin",
    )


class Motivos(Base, StatusMixin):
    """
    Rejection/change motives catalog.

    Defines reasons for stage changes or rejections
    (e.g., "No cumple requisitos", "Cliente desiste").
    """

    __tablename__ = "motivos"
    __table_args__ = {"mysql_charset": "latin1"}

    # Primary Key
    id_motivo: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Motive Information
    motivo: Mapped[str | None] = mapped_column(String(100))
    descripcion: Mapped[str | None] = mapped_column(String(120))

    # estatus from StatusMixin (NOT NULL)

    # ==================== RELATIONSHIPS ====================

    # Stages where this motive is valid
    etapas_motivos: Mapped[list["EtapasMotivos"]] = relationship(
        "EtapasMotivos", back_populates="motivo", lazy="selectin"
    )

    def __repr__(self) -> str:
        """String representation."""
        return f"<Motivos(id={self.id_motivo}, motivo='{self.motivo}')>"


class EstatusEtapa(Base, StatusMixin):
    """
    Stage status catalog.

    Defines possible statuses for stages (e.g., "Pendiente", "En proceso", "Completado").
    """

    __tablename__ = "estatus_etapa"
    __table_args__ = {"mysql_charset": "latin1"}

    # Primary Key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Status Information
    descripcion: Mapped[str] = mapped_column(String(255), nullable=False)
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    # estatus from StatusMixin (NOT NULL)

    def __repr__(self) -> str:
        """String representation."""
        return f"<EstatusEtapa(id={self.id}, descripcion='{self.descripcion}')>"
