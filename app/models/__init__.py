"""
Models Package

Import all models here to ensure they're registered with SQLAlchemy.
Models must be imported before creating tables or migrations.

Model Organization:
    - oferta: Ofertas de crédito para motocicletas
"""

# Core Entities
from app.models.oferta import Oferta

__all__ = [
    # Core Entities
    "Oferta",
]
