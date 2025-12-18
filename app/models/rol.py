"""
Rol (Role) model.

User roles and permissions management.
"""

from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, StatusMixin

if TYPE_CHECKING:
    from app.models.usuario import Usuario
    from app.models.etapas_rol import EtapasRol, EtapasRolGenerico, EtapasRolVento
    from app.models.etapas_motivos import EtapasMotivos


class Rol(Base, StatusMixin):
    """
    User role/profile.

    Defines roles (e.g., Promoter, Admin, Analyst) that determine
    user permissions and workflow access.
    """

    __tablename__ = "rol"
    __table_args__ = {"mysql_charset": "utf8"}

    # Primary Key
    pk_rol: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Role Information
    rol_nombre: Mapped[str | None] = mapped_column(String(45))
    rol_descripcion: Mapped[str | None] = mapped_column(String(45))

    # estatus from StatusMixin (NOT NULL in DB)

    # ==================== RELATIONSHIPS ====================

    # One-to-Many: Users with this role
    usuarios: Mapped[list["Usuario"]] = relationship(
        "Usuario", back_populates="rol", lazy="selectin"
    )

    # One-to-Many: Workflow permissions
    etapas_rol: Mapped[list["EtapasRol"]] = relationship(
        "EtapasRol", back_populates="rol", lazy="selectin"
    )

    etapas_rol_generico: Mapped[list["EtapasRolGenerico"]] = relationship(
        "EtapasRolGenerico", back_populates="rol", lazy="selectin"
    )

    etapas_rol_vento: Mapped[list["EtapasRolVento"]] = relationship(
        "EtapasRolVento", back_populates="rol", lazy="selectin"
    )

    # One-to-Many: Valid motives for this role
    etapas_motivos: Mapped[list["EtapasMotivos"]] = relationship(
        "EtapasMotivos", back_populates="rol", lazy="selectin"
    )

    def __repr__(self) -> str:
        """String representation."""
        return f"<Rol(id={self.pk_rol}, nombre='{self.rol_nombre}')>"
