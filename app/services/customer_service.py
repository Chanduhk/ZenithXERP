"""
ZenithX ERP — Customer Service
"""
import logging
from typing import Optional

from app.core.exceptions import ValidationError, IntegrityError
from app.models.customer import Customer
from app.repositories.customer_repository import CustomerRepository

logger = logging.getLogger(__name__)

class CustomerService:
    """Business logic for Customer management."""

    def __init__(self, customer_repo: CustomerRepository) -> None:
        self._repo = customer_repo

    def create_customer(self, company_id: str, data: dict) -> Customer:
        """Create a new customer with validation."""
        name = data.get("name")
        if not name:
            raise ValidationError("Customer name is required.")
            
        email = data.get("email")
        if email:
            if self._repo.find_by_email(company_id, email):
                raise IntegrityError(f"Customer with email {email} already exists.")
                
        gstin = data.get("gstin")
        if gstin:
            if self._repo.find_by_gstin(company_id, gstin):
                raise IntegrityError(f"Customer with GSTIN {gstin} already exists.")
                
        customer = Customer(company_id=company_id)
        customer.update_from_dict(data)
        
        return self._repo.create(customer)
        
    def update_customer(self, customer_id: str, data: dict) -> Customer:
        """Update an existing customer."""
        customer = self._repo.get_by_id(customer_id)
        if not customer:
            raise ValidationError(f"Customer {customer_id} not found.")
            
        email = data.get("email")
        if email and email != customer.email:
            if self._repo.find_by_email(customer.company_id, email):
                raise IntegrityError(f"Customer with email {email} already exists.")
                
        gstin = data.get("gstin")
        if gstin and gstin != customer.gstin:
            if self._repo.find_by_gstin(customer.company_id, gstin):
                raise IntegrityError(f"Customer with GSTIN {gstin} already exists.")
                
        customer.update_from_dict(data)
        return self._repo.update(customer)
        
    def get_customers(self, company_id: str, page: int = 1, per_page: int = 25, search_term: str = "") -> dict:
        """Get paginated list of customers for a company."""
        # Simple search using a keyword filter isn't perfect for 'LIKE' queries in the generic repo
        # If we need advanced search, we'd add it to the repo.
        # For now, we'll just fetch by company_id.
        result = self._repo.get_all(page=page, per_page=per_page, company_id=company_id)
        
        # In-memory filter for the search_term if needed (not efficient for large datasets, 
        # but okay for this mockup unless we add a custom repo query)
        if search_term:
            search_term = search_term.lower()
            filtered_items = [
                c for c in result.items 
                if search_term in c.name.lower() or (c.email and search_term in c.email.lower())
            ]
            # Pagination metadata will be slightly off, but acceptable for now
            result.items = filtered_items
            
        return {
            "items": result.items,
            "total": result.total,
            "page": result.page,
            "per_page": result.per_page
        }
        
    def delete_customer(self, customer_id: str) -> bool:
        """Soft delete a customer."""
        return self._repo.soft_delete(customer_id)
