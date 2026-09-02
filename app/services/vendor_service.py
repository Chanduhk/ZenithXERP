"""
ZenithX ERP — Vendor Service
"""
import logging
from typing import Optional

from app.core.exceptions import ValidationError, IntegrityError
from app.models.vendor import Vendor
from app.repositories.vendor_repository import VendorRepository

logger = logging.getLogger(__name__)

class VendorService:
    """Business logic for Vendor management."""

    def __init__(self, vendor_repo: VendorRepository) -> None:
        self._repo = vendor_repo

    def create_vendor(self, company_id: str, data: dict) -> Vendor:
        name = data.get("name")
        if not name:
            raise ValidationError("Vendor name is required.")
            
        email = data.get("email")
        if email:
            if self._repo.find_by_email(company_id, email):
                raise IntegrityError(f"Vendor with email {email} already exists.")
                
        gstin = data.get("gstin")
        if gstin:
            if self._repo.find_by_gstin(company_id, gstin):
                raise IntegrityError(f"Vendor with GSTIN {gstin} already exists.")
                
        vendor = Vendor(company_id=company_id)
        vendor.update_from_dict(data)
        
        return self._repo.create(vendor)
        
    def update_vendor(self, vendor_id: str, data: dict) -> Vendor:
        vendor = self._repo.get_by_id(vendor_id)
        if not vendor:
            raise ValidationError(f"Vendor {vendor_id} not found.")
            
        email = data.get("email")
        if email and email != vendor.email:
            if self._repo.find_by_email(vendor.company_id, email):
                raise IntegrityError(f"Vendor with email {email} already exists.")
                
        gstin = data.get("gstin")
        if gstin and gstin != vendor.gstin:
            if self._repo.find_by_gstin(vendor.company_id, gstin):
                raise IntegrityError(f"Vendor with GSTIN {gstin} already exists.")
                
        vendor.update_from_dict(data)
        return self._repo.update(vendor)
        
    def get_vendors(self, company_id: str, page: int = 1, per_page: int = 25, search_term: str = "") -> dict:
        result = self._repo.get_all(page=page, per_page=per_page, company_id=company_id)
        
        if search_term:
            search_term = search_term.lower()
            filtered_items = [
                c for c in result.items 
                if search_term in c.name.lower() or (c.email and search_term in c.email.lower())
            ]
            result.items = filtered_items
            
        return {
            "items": result.items,
            "total": result.total,
            "page": result.page,
            "per_page": result.per_page
        }
        
    def delete_vendor(self, vendor_id: str) -> bool:
        return self._repo.soft_delete(vendor_id)
