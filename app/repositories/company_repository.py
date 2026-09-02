"""
ZenithX ERP — Company Repository
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database.session import DatabaseSession
from app.models.company import Company, UserCompany
from app.repositories.base_repository import BaseRepository


class CompanyRepository(BaseRepository[Company]):
    """Data-access layer for ``Company`` entities."""

    def __init__(self, session: Session) -> None:
        super().__init__(Company, session)

    def find_by_gstin(self, gstin: str) -> Optional[Company]:
        """Find a company by its GSTIN."""
        return self._find_one(Company.gstin == gstin)

    def find_by_name(self, name: str) -> Optional[Company]:
        """Find a company by exact name match."""
        return self._find_one(Company.name == name)

    def get_active_companies(self) -> list[Company]:
        """Return all active companies without requiring authentication."""
        stmt = (
            select(Company)
            .where(
                Company.is_deleted == False,  # noqa: E712
                Company.is_active == True,  # noqa: E712
            )
            .order_by(Company.name)
        )
        items = list(self._session.execute(stmt).scalars().all())
        for item in items:
            self._session.expunge(item)
        return items

    def get_user_companies(self, user_id: str) -> list[Company]:
        """Return all companies accessible by a given user."""
        stmt = (
            select(Company)
            .join(UserCompany, UserCompany.company_id == Company.id)
            .where(
                UserCompany.user_id == user_id,
                Company.is_deleted == False,  # noqa: E712
                Company.is_active == True,  # noqa: E712
            )
            .order_by(Company.name)
        )
        items = list(self._session.execute(stmt).scalars().all())
        for item in items:
            self._session.expunge(item)
        return items

    def get_user_default_company(self, user_id: str) -> Optional[Company]:
        """Return the user's default company, or None."""
        stmt = (
            select(Company)
            .join(UserCompany, UserCompany.company_id == Company.id)
            .where(
                UserCompany.user_id == user_id,
                UserCompany.is_default_company == True,  # noqa: E712
                Company.is_deleted == False,  # noqa: E712
            )
        )
        result = self._session.execute(stmt).scalar_one_or_none()
        if result is not None:
            self._session.expunge(result)
        return result

    def add_user_to_company(
        self,
        user_id: str,
        company_id: str,
        is_default_company: bool = False,
        role_id: Optional[str] = None,
    ) -> UserCompany:
        """Associate a user with a company."""
        link = UserCompany(
            user_id=user_id,
            company_id=company_id,
            is_default_company=is_default_company,
            role_id=role_id,
        )
        self._session.add(link)
        self._session.commit()
        self._session.refresh(link)
        self._session.expunge(link)
        return link

    def remove_user_from_company(self, user_id: str, company_id: str) -> bool:
        """Remove the association between a user and a company."""
        stmt = select(UserCompany).where(
            UserCompany.user_id == user_id,
            UserCompany.company_id == company_id,
        )
        link = self._session.execute(stmt).scalar_one_or_none()
        if link is None:
            return False
        self._session.delete(link)
        self._session.flush()
        return True

    def user_company_count(self, user_id: str) -> int:
        """Return the number of companies a user has access to."""
        from sqlalchemy import func
        stmt = select(func.count(UserCompany.id)).where(
            UserCompany.user_id == user_id,
        )
        return self._session.execute(stmt).scalar() or 0

    def hard_delete_company(self, company_id: str) -> None:
        """Permanently delete a company and all of its associated records."""
        from sqlalchemy import text
        
        # Order matters to prevent foreign key constraint violations
        # (if PRAGMA foreign_keys = ON is enabled)
        tables = [
            "audit_logs", "app_settings", "notifications",
            "invoice_items", "sales_return_items", "quotation_line_items", "quotation_rooms", 
            "vendor_bill_items", "purchase_order_items", "vendor_return_items",
            "payments", "vendor_payments", "eway_bills",
            "invoices", "sales_returns", "quotations", "vendor_bills", "purchase_orders", "vendor_returns",
            "task_dependencies", "labor_logs", "project_costs", "project_tasks", "project_rooms", "project_floors", "project_stages", "billing_stages",
            "projects", "project_sites", "labor_categories", 
            "stock_transactions", "inventory_items", "documents",
            "customers", "vendors", "products", "services", "warehouses",
            "api_user_company_access", "user_companies",
        ]
        
        for table in tables:
            stmt = text(f"DELETE FROM {table} WHERE company_id = :cid")
            self._session.execute(stmt, {"cid": company_id})
            
        stmt = text("DELETE FROM companies WHERE id = :cid")
        self._session.execute(stmt, {"cid": company_id})
        self._session.commit()

