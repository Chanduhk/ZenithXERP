"""
ZenithX ERP — Product Service
"""
import logging
from typing import Optional

from app.core.exceptions import ValidationError, IntegrityError
from app.models.product import Product
from app.repositories.product_repository import ProductRepository

logger = logging.getLogger(__name__)

class ProductService:
    """Business logic for Product management."""

    def __init__(self, product_repo: ProductRepository) -> None:
        self._repo = product_repo

    def create_product(self, company_id: str, data: dict) -> Product:
        name = data.get("name")
        if not name:
            raise ValidationError("Product name is required.")
            
        sku = data.get("sku")
        if sku:
            if self._repo.find_by_sku(company_id, sku):
                raise IntegrityError(f"Product with SKU {sku} already exists.")
                
        product = Product(company_id=company_id)
        if "current_stock" not in data:
            data = dict(data)
            data["current_stock"] = float(data.get("opening_stock") or 0)
        product.update_from_dict(data)
        
        return self._repo.create(product)
        
    def update_product(self, product_id: str, data: dict) -> Product:
        product = self._repo.get_by_id(product_id)
        if not product:
            raise ValidationError(f"Product {product_id} not found.")
            
        sku = data.get("sku")
        if sku and sku != product.sku:
            if self._repo.find_by_sku(product.company_id, sku):
                raise IntegrityError(f"Product with SKU {sku} already exists.")
                
        product.update_from_dict(data)
        return self._repo.update(product)
        
    def get_products(self, company_id: str, page: int = 1, per_page: int = 25, search_term: str = "") -> dict:
        result = self._repo.get_all(page=page, per_page=per_page, company_id=company_id)
        
        if search_term:
            search_term = search_term.lower()
            filtered_items = [
                p for p in result.items 
                if search_term in p.name.lower() or (p.sku and search_term in p.sku.lower())
            ]
            result.items = filtered_items
            
        return {
            "items": result.items,
            "total": result.total,
            "page": result.page,
            "per_page": result.per_page
        }
        
    def delete_product(self, product_id: str) -> bool:
        return self._repo.soft_delete(product_id)
