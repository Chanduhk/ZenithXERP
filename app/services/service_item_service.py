"""
ZenithX ERP — Service Catalog Service
"""
import logging
from typing import Optional

from app.core.exceptions import ValidationError, DuplicateResourceError
from app.models.service import Service
from app.repositories.service_repository import ServiceRepository

logger = logging.getLogger(__name__)

class ServiceItemService:
    """Business logic for Service catalog management."""

    def __init__(self, service_repo: ServiceRepository) -> None:
        self._repo = service_repo

    def create_service(self, company_id: str, data: dict) -> Service:
        name = data.get("name")
        if not name:
            raise ValidationError("Service name is required.")
            
        service_item = Service(company_id=company_id)
        service_item.update_from_dict(data)
        
        return self._repo.create(service_item)
        
    def update_service(self, service_id: str, data: dict) -> Service:
        service_item = self._repo.get_by_id(service_id)
        if not service_item:
            raise ValidationError(f"Service {service_id} not found.")
            
        service_item.update_from_dict(data)
        return self._repo.update(service_item)
        
    def get_services(self, company_id: str, page: int = 1, per_page: int = 25, search_term: str = "") -> dict:
        result = self._repo.get_all(page=page, per_page=per_page, company_id=company_id)
        
        if search_term:
            search_term = search_term.lower()
            filtered_items = [
                s for s in result.items 
                if search_term in s.name.lower()
            ]
            result.items = filtered_items
            
        return {
            "items": result.items,
            "total": result.total,
            "page": result.page,
            "per_page": result.per_page
        }
        
    def delete_service(self, service_id: str) -> bool:
        return self._repo.soft_delete(service_id)
