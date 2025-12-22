"""
RBAC Repository - Data Access Layer.

Handles all database queries for RBAC-related operations.
"""

from typing import Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.sql import Select

from app.models import Usuario, Sucursal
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

    async def get_user_with_sucursal(self, username: str) -> Optional[Tuple[Usuario, Optional[Sucursal]]]:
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

        result = await self.db.execute(stmt)
        row = result.first()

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
