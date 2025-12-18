"""
Repository layer for data access.

Repositories encapsulate all database queries and provide a clean interface
for the service layer.
"""

from .oferta_repository import OfertaRepository

__all__ = ['OfertaRepository']
