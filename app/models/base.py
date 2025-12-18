"""
Base classes and mixins for SQLAlchemy models.

Provides reusable base classes and mixins for common patterns across models.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import Integer, DateTime
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""

    pass


class TimestampMixin:
    """
    Mixin for created/updated timestamp tracking.

    Adds:
    - fecha_creacion: Auto-set on insert
    - fecha_modificacion: Auto-update on change
    """

    @declared_attr.directive
    def fecha_creacion(cls) -> Mapped[datetime]:
        """Record creation timestamp."""
        return mapped_column(DateTime, default=datetime.now, nullable=False)

    @declared_attr.directive
    def fecha_modificacion(cls) -> Mapped[datetime | None]:
        """Last modification timestamp."""
        return mapped_column(
            DateTime, default=datetime.now, onupdate=datetime.now, nullable=True
        )


class StatusMixin:
    """
    Mixin for status tracking (soft delete pattern).

    Adds:
    - estatus: Status field (1=active, 0=inactive)
    """

    @declared_attr.directive
    def estatus(cls) -> Mapped[int]:
        """Status flag (1=active, 0=inactive)."""
        return mapped_column(Integer, nullable=False, default=1)


class UserTrackingMixin:
    """
    Mixin for user action tracking.

    Adds:
    - fk_usuario: User who created the record
    - fk_usuario_modificacion: User who last modified
    """

    @declared_attr.directive
    def fk_usuario(cls) -> Mapped[int | None]:
        """User who created this record."""
        return mapped_column(Integer, nullable=True)

    @declared_attr.directive
    def fk_usuario_modificacion(cls) -> Mapped[int | None]:
        """User who last modified this record."""
        return mapped_column(Integer, nullable=True)
