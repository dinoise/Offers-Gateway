"""
Usuario (User) model.

System users (operators, promoters, administrators).
"""

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.config import settings
from app.models.base import Base, StatusMixin

# Check if running in production
_is_production = settings.environment.lower() in ("production", "prod")

if TYPE_CHECKING:
    from app.models.bitacoras import (
        BitacoraEstatusEtapa,
        BitacoraUsuarioEtapa,
        OfertaBitacora,
        PersonaBitacora,
    )
    from app.models.complementarios import Sucursal
    from app.models.nivel import UsuarioNivel
    from app.models.oferta import Oferta
    from app.models.rol import Rol


class Usuario(Base, StatusMixin):
    """
    System user.

    Represents internal users (promoters, analysts, administrators)
    who operate the credit system.
    """

    __tablename__ = "usuario"
    __table_args__ = {"mysql_charset": "latin1"}

    # Primary Key
    pk_usuario: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Authentication
    usuario: Mapped[str | None] = mapped_column(String(45))
    contrasena: Mapped[str | None] = mapped_column(String(200))
    correo: Mapped[str | None] = mapped_column(String(45))

    # Personal Information
    primer_nombre: Mapped[str | None] = mapped_column(String(100))
    segundo_nombre: Mapped[str | None] = mapped_column(String(100))
    apellido_paterno: Mapped[str | None] = mapped_column(String(45))
    apellido_materno: Mapped[str | None] = mapped_column(String(45))
    curp: Mapped[str | None] = mapped_column(String(45))
    rfc: Mapped[str | None] = mapped_column(String(45))
    telefono: Mapped[str | None] = mapped_column(String(45))

    # Foreign Keys
    fk_rol: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("rol.pk_rol", name="fk_rol_usuario")
    )
    fk_sucursal: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("sucursal.pk_sucursal", name="fk_sucursal_usuario")
    )

    # Additional Fields
    estatus_respaldo: Mapped[int | None] = mapped_column(Integer)
    # estatus from StatusMixin

    # ==================== RELATIONSHIPS ====================

    # Many-to-One: User belongs to a role
    rol: Mapped["Rol | None"] = relationship("Rol", back_populates="usuarios", lazy="noload")

    # Many-to-One: User belongs to a branch
    sucursal: Mapped["Sucursal | None"] = relationship(
        "Sucursal", foreign_keys=[fk_sucursal], back_populates="usuarios", lazy="noload"
    )

    # One-to-Many: Offers created by this user
    ofertas_creadas: Mapped[list["Oferta"]] = relationship(
        "Oferta",
        foreign_keys="Oferta.fk_usuario_creacion",
        back_populates="usuario_creacion",
        lazy="noload",
    )

    # One-to-Many: Offer audit logs
    oferta_bitacoras: Mapped[list["OfertaBitacora"]] = relationship(
        "OfertaBitacora", back_populates="usuario", lazy="noload"
    )

    # One-to-Many: Person audit logs
    persona_bitacoras: Mapped[list["PersonaBitacora"]] = relationship(
        "PersonaBitacora", back_populates="usuario", lazy="noload"
    )

    # One-to-Many: User-stage assignments (as executor)
    bitacora_usuario_etapa_ejecutor: Mapped[list["BitacoraUsuarioEtapa"]] = relationship(
        "BitacoraUsuarioEtapa",
        foreign_keys="BitacoraUsuarioEtapa.fk_usuario",
        back_populates="usuario_ejecutor",
        lazy="noload",
    )

    # One-to-Many: User-stage assignments (as responsible)
    bitacora_usuario_etapa_responsable: Mapped[list["BitacoraUsuarioEtapa"]] = relationship(
        "BitacoraUsuarioEtapa",
        foreign_keys="BitacoraUsuarioEtapa.fk_usuario_etapa",
        back_populates="usuario_responsable",
        lazy="noload",
    )

    # One-to-Many: Status change logs
    bitacora_estatus_etapa: Mapped[list["BitacoraEstatusEtapa"]] = relationship(
        "BitacoraEstatusEtapa", back_populates="usuario", lazy="noload"
    )

    # One-to-Many: Geographic level assignments
    niveles_asignados: Mapped[list["UsuarioNivel"]] = relationship(
        "UsuarioNivel",
        foreign_keys="UsuarioNivel.fk_usuario",
        back_populates="usuario",
        lazy="noload",
    )

    def __repr__(self) -> str:
        """String representation."""
        nombre_completo = f"{self.primer_nombre or ''} {self.apellido_paterno or ''}".strip()
        return (
            f"<Usuario(id={self.pk_usuario}, usuario='{self.usuario}', nombre='{nombre_completo}')>"
        )

    @property
    def nombre_completo(self) -> str:
        """Full name of the user."""
        partes = [
            self.primer_nombre,
            self.segundo_nombre,
            self.apellido_paterno,
            self.apellido_materno,
        ]
        return " ".join(p for p in partes if p)


# Conditionally add 'grants' column only for non-production environments
# NOTE: 'grants' column only exists in dev database, not in prod
if not _is_production:
    Usuario.grants = mapped_column(String(20))
