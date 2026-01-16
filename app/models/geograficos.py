"""
Geographic hierarchy models.

Models for divisional and regional organizational levels.
These tables define the geographic/organizational structure of the company.
"""

from typing import TYPE_CHECKING

from sqlalchemy import Integer, String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, StatusMixin

if TYPE_CHECKING:
    from app.models.nivel import UsuarioNivel


class Divisional(Base, StatusMixin):
    """
    Divisional organizational unit.

    Represents the highest geographic level in the organizational hierarchy.
    A divisional can contain multiple regionals.
    """

    __tablename__ = "divisional"
    __table_args__ = {"mysql_charset": "latin1"}

    # Primary Key
    id_divisional: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    # Division Information
    nombre: Mapped[str | None] = mapped_column(String(100))
    clave: Mapped[str | None] = mapped_column(String(50))

    # estatus from StatusMixin

    # ==================== RELATIONSHIPS ====================

    # One-to-Many: Divisional has multiple regionales
    regionales: Mapped[list["Regional"]] = relationship(
        "Regional",
        back_populates="divisional",
        lazy="noload"
    )

    # One-to-Many: Divisional can have multiple user assignments
    usuarios_asignados: Mapped[list["UsuarioNivel"]] = relationship(
        "UsuarioNivel",
        foreign_keys="UsuarioNivel.fk_divisional",
        back_populates="divisional",
        lazy="noload"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<Divisional(id={self.id_divisional}, "
            f"nombre='{self.nombre}', clave='{self.clave}')>"
        )


class Regional(Base, StatusMixin):
    """
    Regional organizational unit.

    Represents a regional level in the organizational hierarchy.
    A regional belongs to a divisional and can contain multiple sucursales.
    """

    __tablename__ = "regional"
    __table_args__ = {"mysql_charset": "latin1"}

    # Primary Key
    id_regional: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    # Regional Information
    nombre: Mapped[str | None] = mapped_column(String(100))
    clave: Mapped[str | None] = mapped_column(String(50))

    # Foreign Keys
    fk_divisional: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("divisional.id_divisional", name="regional_ibfk_1"),
        index=True
    )

    # estatus from StatusMixin

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: Regional belongs to a divisional
    divisional: Mapped["Divisional | None"] = relationship(
        "Divisional",
        back_populates="regionales",
        lazy="noload"
    )

    # One-to-Many: Regional can have multiple user assignments
    usuarios_asignados: Mapped[list["UsuarioNivel"]] = relationship(
        "UsuarioNivel",
        foreign_keys="UsuarioNivel.fk_regional",
        back_populates="regional",
        lazy="noload"
    )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<Regional(id={self.id_regional}, "
            f"nombre='{self.nombre}', divisional_id={self.fk_divisional})>"
        )
