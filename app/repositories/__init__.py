"""
Repository layer for data access.

Repositories encapsulate all database queries and provide a clean interface
for the service layer.
"""

from .oferta_repository import OfertaRepository
from .rbac_repository import RBACRepository

__all__ = [
    "OfertaRepository",
    "RBACRepository",
]
