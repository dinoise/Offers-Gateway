"""
RBAC Repository - Data Access Layer.

Handles all database queries for RBAC-related operations.
"""

from typing import Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import Result, Row, select
from sqlalchemy.sql import Select

from app.models import Usuario, Sucursal, UsuarioNivel, Entidad, Nivel, Regional, Divisional
from app.core.logging import get_logger

logger = get_logger(__name__)


class RBACRepository:
    """Repository for RBAC data access."""

    def __init__(self, db: AsyncSession):
        """
        Initialize repository with database session.

        Args:
            db: AsyncSession for database operations
        """
        self.db = db

    async def get_user_with_sucursal(self, username: str) -> Optional[Row[Tuple[Usuario, Sucursal]]]:
        """
        Get user with their sucursal information.

        Args:
            username: Username to lookup

        Returns:
            Tuple of (Usuario, Sucursal) or None if user not found
        """
        stmt = (
            select(Usuario, Sucursal)
            .outerjoin(Sucursal, Usuario.fk_sucursal == Sucursal.pk_sucursal)
            .where(Usuario.usuario == username)
        )

        result: Result[Tuple[Usuario, Sucursal]] = await self.db.execute(stmt)
        row: Row[Tuple[Usuario, Sucursal]] | None = result.first()

        if not row:
            logger.warning(f"Usuario '{username}' not found in database")
            return None

        logger.debug(f"Retrieved user '{username}' with sucursal info")
        return row

    async def get_user_role(self, username: str) -> Optional[int]:
        """
        Get user's role ID.

        Args:
            username: Username to lookup

        Returns:
            Role ID (fk_rol) or None if user not found
        """
        stmt = select(Usuario.fk_rol).where(Usuario.usuario == username)

        result = await self.db.execute(stmt)
        row = result.first()

        if not row:
            logger.warning(f"Usuario '{username}' not found in database")
            return None

        logger.debug(f"Retrieved role for user '{username}': {row.fk_rol}")
        return row.fk_rol

    def build_user_query(self) -> Select:
        """
        Build base SELECT query for Usuario.

        Returns:
            Base SELECT statement
        """
        return select(Usuario)

    def add_username_filter(self, stmt: Select, username: str) -> Select:
        """
        Add username filter to query.

        Args:
            stmt: Base SELECT statement
            username: Username value to filter by

        Returns:
            Modified SELECT statement
        """
        return stmt.where(Usuario.usuario == username)

    async def get_usuario_nivel(
        self, user_pk: int
    ) -> Optional[Row[Tuple[UsuarioNivel, Entidad, Nivel, Regional, Divisional]]]:
        """
        Get active geographic level assignment for a user with regional/divisional info.

        Args:
            user_pk: User's primary key

        Returns:
            Tuple of (UsuarioNivel, Entidad, Nivel, Regional, Divisional) or None if not assigned
            Regional and Divisional may be None if not assigned in usuario_nivel
        """
        stmt = (
            select(UsuarioNivel, Entidad, Nivel, Regional, Divisional)
            .join(Entidad, UsuarioNivel.fk_entidad == Entidad.id_entidad)
            .join(Nivel, Entidad.fk_nivel == Nivel.id_nivel)
            .outerjoin(Regional, UsuarioNivel.fk_regional == Regional.id_regional)
            .outerjoin(Divisional, UsuarioNivel.fk_divisional == Divisional.id_divisional)
            .where(UsuarioNivel.fk_usuario == user_pk)
            .where(UsuarioNivel.estatus == 1)  # Only active assignments
            .order_by(UsuarioNivel.fecha_alta.desc())  # Most recent first
        )

        result = await self.db.execute(stmt)
        row = result.first()

        if row:
            regional_name = row.Regional.nombre if row.Regional else "N/A"
            divisional_name = row.Divisional.nombre if row.Divisional else "N/A"
            logger.debug(
                f"Found usuario_nivel for user {user_pk}: "
                f"entidad={row.Entidad.nombre}, nivel={row.Nivel.nombre}, "
                f"regional={regional_name}, divisional={divisional_name}"
            )
        else:
            logger.debug(f"No active usuario_nivel found for user {user_pk}")

        return row

    async def get_child_entities(self, parent_id: int) -> list[int]:
        """
        Get all child entity IDs recursively.

        Args:
            parent_id: Parent entity ID

        Returns:
            List of child entity IDs (including descendants)
        """
        # Get direct children
        stmt = (
            select(Entidad.id_entidad)
            .where(Entidad.id_parent == parent_id)
            .where(Entidad.estatus == 1)
        )

        result = await self.db.execute(stmt)
        children = [row.id_entidad for row in result]

        # Recursively get grandchildren
        all_descendants = children.copy()
        for child_id in children:
            grandchildren = await self.get_child_entities(child_id)
            all_descendants.extend(grandchildren)

        logger.debug(
            f"Found {len(all_descendants)} descendant entities for parent {parent_id}"
        )

        return all_descendants
