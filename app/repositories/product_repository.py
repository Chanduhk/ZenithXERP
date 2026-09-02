from sqlalchemy.orm import Session
"""
ZenithX ERP — Product Repository
"""

from typing import Optional
from app.database.session import DatabaseSession
from app.models.product import Product
from app.repositories.base_repository import BaseRepository

class ProductRepository(BaseRepository[Product]):
    """Repository for Product data access."""

    def __init__(self, session: Session) -> None:
        super().__init__(Product, session)

    def find_by_sku(self, company_id: str, sku: str) -> Optional[Product]:
        """Find a product by SKU within a specific company."""
        return self._find_one(
            Product.company_id == company_id,
            Product.sku == sku
        )
