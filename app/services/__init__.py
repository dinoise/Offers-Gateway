"""
Service layer for business logic.

Services orchestrate business operations using repositories and other services.
They contain business rules and validation logic.
"""

from .oferta_service import OfertaService

__all__ = ['OfertaService']
