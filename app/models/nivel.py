"""
Geographic hierarchy models.

Models for nivel (hierarchy levels), entidad (geographic entities),
and usuario_nivel (user-entity assignments).
"""

from typing import TYPE_CHECKING, Optional
from datetime import datetime

from sqlalchemy import Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.core.config import settings

# Check if running in production
_is_production = settings.environment.lower() in ("production", "prod")

if TYPE_CHECKING:
    from app.models.usuario import Usuario
    from app.models.complementarios import Distribuidor
    from app.models.geograficos import Regional, Divisional


class Nivel(Base):
    """
    Hierarchy level catalog.

    Defines organizational hierarchy levels (e.g., Dirección, División, Región, Supervisión).
    """

    __tablename__ = "nivel"
    __table_args__ = {"mysql_charset": "latin1"}

    # Primary Key
    id_nivel: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Level Information
    nombre: Mapped[str | None] = mapped_column(String(50))
    estatus: Mapped[int | None] = mapped_column(Integer)
    orden: Mapped[int | None] = mapped_column(Integer)

    # ==================== RELATIONSHIPS ====================

    # One-to-Many: Level has multiple entities
    entidades: Mapped[list["Entidad"]] = relationship(
        "Entidad", back_populates="nivel", lazy="noload"
    )

    def __repr__(self) -> str:
        """String representation."""
        return f"<Nivel(id={self.id_nivel}, nombre='{self.nombre}', orden={self.orden})>"


class Entidad(Base):
    """
    Geographic/organizational entity.

    Represents organizational entities in a tree hierarchy (e.g., divisions, regions, branches).
    Each entity belongs to a nivel and can have parent/child relationships.
    """

    __tablename__ = "entidad"
    __table_args__ = {"mysql_charset": "latin1"}

    # Primary Key
    id_entidad: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Entity Information
    nombre: Mapped[str | None] = mapped_column(String(50))
    estatus: Mapped[int | None] = mapped_column(Integer)

    # Hierarchy
    id_parent: Mapped[int | None] = mapped_column(Integer)  # Parent entity ID

    # Foreign Keys
    fk_nivel: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("nivel.id_nivel", name="entidad_ibfk_1"), index=True
    )
    fk_entidad: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("entidad.id_entidad", name="entidad_ibfk_2"), index=True
    )

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Entity belongs to a nivel
    nivel: Mapped["Nivel | None"] = relationship(
        "Nivel", back_populates="entidades", lazy="noload"
    )

    # Self-referencing: Parent entity
    parent: Mapped["Entidad | None"] = relationship(
        "Entidad",
        remote_side=[id_entidad],
        foreign_keys=[fk_entidad],
        back_populates="children",
        lazy="noload"
    )

    # Self-referencing: Child entities
    children: Mapped[list["Entidad"]] = relationship(
        "Entidad",
        back_populates="parent",
        lazy="noload"
    )

    # One-to-Many: Entity has multiple user assignments
    usuarios_asignados: Mapped[list["UsuarioNivel"]] = relationship(
        "UsuarioNivel", back_populates="entidad", lazy="noload"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<Entidad(id={self.id_entidad}, nombre='{self.nombre}', "
            f"nivel_id={self.fk_nivel}, parent={self.id_parent})>"
        )


class UsuarioNivel(Base):
    """
    User-entity assignment.

    Assigns users to specific geographic/organizational entities,
    defining their geographic scope of access.

    Includes references to regional and divisional levels for
    direct geographic filtering.
    """

    __tablename__ = "usuario_nivel"
    __table_args__ = {"mysql_charset": "latin1"}

    # Primary Key
    id_usuario_nivel: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    # Assignment Information
    nombre: Mapped[str | None] = mapped_column(String(50))
    estatus: Mapped[int | None] = mapped_column(Integer)

    # Foreign Keys
    fk_distribuidor: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("distribuidor.pk_distribuidor", name="usuario_nivel_ibfk_4"),
        index=True
    )
    fk_usuario: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("usuario.pk_usuario", name="usuario_nivel_ibfk_1"),
        index=True
    )
    fk_regional: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("regional.id_regional", name="usuario_nivel_ibfk_2"),
        index=True
    )
    fk_divisional: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("divisional.id_divisional", name="usuario_nivel_ibfk_3"),
        index=True
    )
    fk_entidad: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("entidad.id_entidad", name="usuario_nivel_ibfk_7"),
        index=True
    )
    fk_usuario_creacion: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("usuario.pk_usuario", name="usuario_nivel_ibfk_5"),
        index=True
    )
    fk_usuario_modifica: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("usuario.pk_usuario", name="usuario_nivel_ibfk_6"),
        index=True
    )

    # Timestamps
    fecha_alta: Mapped[datetime | None] = mapped_column(DateTime)
    fecha_modifica: Mapped[datetime | None] = mapped_column(DateTime)

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Assignment belongs to a user
    usuario: Mapped["Usuario | None"] = relationship(
        "Usuario",
        foreign_keys=[fk_usuario],
        back_populates="niveles_asignados",
        lazy="noload"
    )

    # Many-to-One: Assignment belongs to an entity
    entidad: Mapped["Entidad | None"] = relationship(
        "Entidad", back_populates="usuarios_asignados", lazy="noload"
    )

    # Many-to-One: Assignment belongs to a distribuidor
    distribuidor: Mapped["Distribuidor | None"] = relationship(
        "Distribuidor", foreign_keys=[fk_distribuidor], lazy="noload"
    )

    # Many-to-One: Assignment belongs to a regional
    regional: Mapped["Regional | None"] = relationship(
        "Regional",
        foreign_keys=[fk_regional],
        back_populates="usuarios_asignados",
        lazy="noload"
    )

    # Many-to-One: Assignment belongs to a divisional
    divisional: Mapped["Divisional | None"] = relationship(
        "Divisional",
        foreign_keys=[fk_divisional],
        back_populates="usuarios_asignados",
        lazy="noload"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<UsuarioNivel(id={self.id_usuario_nivel}, "
            f"usuario_id={self.fk_usuario}, entidad_id={self.fk_entidad}, "
            f"regional_id={self.fk_regional}, divisional_id={self.fk_divisional}, "
            f"estatus={self.estatus})>"
        )

# Conditionally add 'orden' column only for non-production environments
# NOTE: 'orden' column only exists in dev database, not in prod
if not _is_production:
    Entidad.orden = mapped_column(Integer)

