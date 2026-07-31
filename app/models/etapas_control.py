"""
Workflow control models.

Models for controlling stage transitions and permissions by role.
"""

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.config import settings
from app.models.base import Base

# EtapasRolGenerico and EtapasRolVento only exist in development database
_is_production = settings.environment.lower() in ("production", "prod")

if TYPE_CHECKING:
    from app.models.catalogos import Etapas, Motivos
    from app.models.rol import Rol


class EtapasRol(Base):
    """
    Stage-to-stage transitions allowed for roles.

    Defines which roles can move offers from one stage to another.
    """

    __tablename__ = "etapas_rol"
    __table_args__ = {"mysql_charset": "latin1"}

    # Primary Key
    id_etapas_rol: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    fk_etapa: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("etapas.id_etapa", name="etapas_rol_ibfk_1"), index=True
    )
    fk_etapa_relacion: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("etapas.id_etapa", name="etapas_rol_ibfk_2"), index=True
    )
    fk_rol: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("rol.pk_rol", name="etapas_rol_ibfk_3"), index=True
    )

    # ==================== RELATIONSHIPS ====================

    etapa_origen: Mapped["Etapas | None"] = relationship(
        "Etapas", foreign_keys=[fk_etapa], back_populates="etapas_rol_origen", lazy="joined"
    )

    etapa_destino: Mapped["Etapas | None"] = relationship(
        "Etapas",
        foreign_keys=[fk_etapa_relacion],
        back_populates="etapas_rol_destino",
        lazy="joined",
    )

    rol: Mapped["Rol | None"] = relationship("Rol", back_populates="etapas_rol", lazy="joined")

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<EtapasRol(id={self.id_etapas_rol}, "
            f"etapa_origen={self.fk_etapa}, "
            f"etapa_destino={self.fk_etapa_relacion}, "
            f"rol={self.fk_rol})>"
        )


# EtapasRolGenerico and EtapasRolVento only exist in development database
if not _is_production:

    class EtapasRolGenerico(Base):
        """
        Generic stage transitions for roles.

        Similar to EtapasRol but for generic workflow.
        Only available in development environment.
        """

        __tablename__ = "etapas_rol_generico"
        __table_args__ = {"mysql_charset": "latin1"}

        # Primary Key
        id_etapas_rol_generico: Mapped[int] = mapped_column(
            Integer, primary_key=True, autoincrement=True
        )

        # Foreign Keys
        fk_etapa: Mapped[int | None] = mapped_column(
            Integer, ForeignKey("etapas.id_etapa", name="etapas_rol_generico_ibfk_1"), index=True
        )
        fk_etapa_relacion: Mapped[int | None] = mapped_column(
            Integer, ForeignKey("etapas.id_etapa", name="etapas_rol_generico_ibfk_2"), index=True
        )
        fk_rol: Mapped[int | None] = mapped_column(
            Integer, ForeignKey("rol.pk_rol", name="etapas_rol_generico_ibfk_3"), index=True
        )

        # ==================== RELATIONSHIPS ====================

        etapa_origen: Mapped["Etapas | None"] = relationship(
            "Etapas",
            foreign_keys=[fk_etapa],
            back_populates="etapas_rol_generico_origen",
            lazy="joined",
        )

        etapa_destino: Mapped["Etapas | None"] = relationship(
            "Etapas",
            foreign_keys=[fk_etapa_relacion],
            back_populates="etapas_rol_generico_destino",
            lazy="joined",
        )

        rol: Mapped["Rol | None"] = relationship(
            "Rol", back_populates="etapas_rol_generico", lazy="joined"
        )

        def __repr__(self) -> str:
            """String representation."""
            return f"<EtapasRolGenerico(id={self.id_etapas_rol_generico})>"

    class EtapasRolVento(Base):
        """
        Vento-specific stage transitions for roles.

        Similar to EtapasRol but specific to Vento workflow.
        Only available in development environment.
        """

        __tablename__ = "etapas_rol_vento"
        __table_args__ = {"mysql_charset": "latin1"}

        # Primary Key
        id_etapas_rol_vento: Mapped[int] = mapped_column(
            Integer, primary_key=True, autoincrement=True
        )

        # Foreign Keys
        fk_etapa: Mapped[int | None] = mapped_column(
            Integer, ForeignKey("etapas.id_etapa", name="etapas_rol_vento_ibfk_1"), index=True
        )
        fk_etapa_relacion: Mapped[int | None] = mapped_column(
            Integer, ForeignKey("etapas.id_etapa", name="etapas_rol_vento_ibfk_2"), index=True
        )
        fk_rol: Mapped[int | None] = mapped_column(
            Integer, ForeignKey("rol.pk_rol", name="etapas_rol_vento_ibfk_3"), index=True
        )

        # ==================== RELATIONSHIPS ====================

        etapa_origen: Mapped["Etapas | None"] = relationship(
            "Etapas",
            foreign_keys=[fk_etapa],
            back_populates="etapas_rol_vento_origen",
            lazy="joined",
        )

        etapa_destino: Mapped["Etapas | None"] = relationship(
            "Etapas",
            foreign_keys=[fk_etapa_relacion],
            back_populates="etapas_rol_vento_destino",
            lazy="joined",
        )

        rol: Mapped["Rol | None"] = relationship(
            "Rol", back_populates="etapas_rol_vento", lazy="joined"
        )

        def __repr__(self) -> str:
            """String representation."""
            return f"<EtapasRolVento(id={self.id_etapas_rol_vento})>"
else:
    EtapasRolGenerico = None  # type: ignore
    EtapasRolVento = None  # type: ignore


class EtapasMotivos(Base):
    """
    Valid motives for each stage and role.

    Defines which rejection/change motives are valid for each
    stage and role combination.
    """

    __tablename__ = "etapas_motivos"
    __table_args__ = {"mysql_charset": "latin1"}

    # Primary Key
    id_etapas_motivos: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    fk_etapa: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("etapas.id_etapa", name="etapas_motivos_ibfk_1"), index=True
    )
    fk_motivo: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("motivos.id_motivo", name="etapas_motivos_ibfk_3"), index=True
    )
    fk_rol: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("rol.pk_rol", name="etapas_motivos_ibfk_2"), index=True
    )

    # ==================== RELATIONSHIPS ====================

    etapa: Mapped["Etapas | None"] = relationship(
        "Etapas", back_populates="etapas_motivos", lazy="joined"
    )

    motivo: Mapped["Motivos | None"] = relationship(
        "Motivos", back_populates="etapas_motivos", lazy="joined"
    )

    rol: Mapped["Rol | None"] = relationship("Rol", back_populates="etapas_motivos", lazy="joined")

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<EtapasMotivos(id={self.id_etapas_motivos}, "
            f"etapa={self.fk_etapa}, "
            f"motivo={self.fk_motivo}, "
            f"rol={self.fk_rol})>"
        )
