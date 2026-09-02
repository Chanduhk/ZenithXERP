"""Database-backed dashboard metrics for the active company."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.invoice import Invoice, InvoiceItem
from app.models.inventory import PurchaseOrder, VendorBill, VendorPayment
from app.models.product import Product
from app.models.project import Project
from app.models.vendor import Vendor


@dataclass(frozen=True)
class DashboardMetrics:
    todays_sales: float
    todays_purchase: float
    todays_expense: float
    todays_income: float
    cash_balance: float
    bank_balance: float
    receivable: float
    payable: float
    inventory_value: float
    low_stock: int
    total_customers: int
    total_vendors: int
    total_products: int
    active_projects: int
    total_invoices: int
    revenue: float
    pending_payments: float
    recent_activity: int
    sales_trend: list[dict]
    purchase_trend: list[dict]
    revenue_trend: list[dict]
    profit_trend: list[dict]
    cash_flow: list[dict]
    top_customers: list[dict]
    top_products: list[dict]
    monthly_analytics: list[dict]
    low_stock_items: list[dict]
    daily_distributions: dict
    sales_history: list[dict]
    purchase_history: list[dict]
    growth_series: dict


class DashboardService:
    """Read-only dashboard aggregation service."""

    def __init__(self, session: Session):
        self._session = session

    def get_company_metrics(self, company_id: str) -> DashboardMetrics:
        try:
            today = date.today()
            revenue = self._sum(Invoice.grand_total, company_id)
            receivable = self._sum(Invoice.balance_due, company_id)
            purchase_total = self._sum_purchase_orders(company_id)
            vendor_bill_total = self._sum_vendor_bills(company_id)
            vendor_payments = self._sum_vendor_payments(company_id)
            inventory_value = self._inventory_value(company_id)
            return DashboardMetrics(
                todays_sales=self._sum_invoice_for_date(company_id, today),
                todays_purchase=self._sum_purchase_for_date(company_id, today) + self._sum_vendor_bill_for_date(company_id, today),
                todays_expense=0.0,
                todays_income=self._sum_invoice_paid_for_date(company_id, today),
                cash_balance=0.0,
                bank_balance=0.0,
                receivable=receivable,
                payable=max(purchase_total + vendor_bill_total - vendor_payments, 0.0),
                inventory_value=inventory_value,
                low_stock=self._low_stock_count(company_id),
                total_customers=self._count(Customer, company_id),
                total_vendors=self._count(Vendor, company_id),
                total_products=self._count(Product, company_id),
                active_projects=self._count(Project, company_id),
                total_invoices=self._count(Invoice, company_id),
                revenue=revenue,
                pending_payments=receivable,
                recent_activity=self._count(Invoice, company_id),
                sales_trend=self._monthly_invoice_totals(company_id),
                purchase_trend=self._monthly_purchase_totals(company_id),
                revenue_trend=self._monthly_invoice_totals(company_id),
                profit_trend=self._monthly_profit_totals(company_id),
                cash_flow=self._monthly_cash_flow(company_id),
                top_customers=self._top_customers(company_id),
                top_products=self._top_products(company_id),
                monthly_analytics=self._monthly_invoice_totals(company_id),
                low_stock_items=self._low_stock_items(company_id),
                daily_distributions=self._daily_distributions(company_id),
                sales_history=self._transaction_history(Invoice, Invoice.invoice_date, Invoice.grand_total, company_id),
                purchase_history=self._transaction_history(VendorBill, VendorBill.bill_date, VendorBill.total_amount, company_id) + self._transaction_history(PurchaseOrder, PurchaseOrder.issue_date, PurchaseOrder.total_amount, company_id),
                growth_series=self._growth_series(company_id),
            )
        finally:
            remove = getattr(self._session, "remove", None)
            if callable(remove):
                remove()

    def as_dict(self, metrics: DashboardMetrics) -> dict:
        return asdict(metrics)

    def _count(self, model, company_id: str) -> int:
        stmt = select(func.count(model.id)).where(model.company_id == company_id)
        if hasattr(model, "is_deleted"):
            stmt = stmt.where(model.is_deleted == False)  # noqa: E712
        return self._session.execute(stmt).scalar() or 0

    def _sum(self, column, company_id: str) -> float:
        stmt = select(func.coalesce(func.sum(column), 0.0)).where(Invoice.company_id == company_id)
        if hasattr(Invoice, "is_deleted"):
            stmt = stmt.where(Invoice.is_deleted == False)  # noqa: E712
        return float(self._session.execute(stmt).scalar() or 0.0)

    def _sum_invoice_for_date(self, company_id: str, value: date) -> float:
        stmt = select(func.coalesce(func.sum(Invoice.grand_total), 0.0)).where(
            Invoice.company_id == company_id,
            Invoice.invoice_date == value,
        )
        if hasattr(Invoice, "is_deleted"):
            stmt = stmt.where(Invoice.is_deleted == False)  # noqa: E712
        return float(self._session.execute(stmt).scalar() or 0.0)

    def _sum_invoice_paid_for_date(self, company_id: str, value: date) -> float:
        stmt = select(func.coalesce(func.sum(Invoice.amount_paid), 0.0)).where(
            Invoice.company_id == company_id,
            Invoice.invoice_date == value,
        )
        if hasattr(Invoice, "is_deleted"):
            stmt = stmt.where(Invoice.is_deleted == False)  # noqa: E712
        return float(self._session.execute(stmt).scalar() or 0.0)

    def _sum_purchase_orders(self, company_id: str) -> float:
        stmt = select(func.coalesce(func.sum(PurchaseOrder.total_amount), 0.0)).where(
            PurchaseOrder.company_id == company_id
        )
        if hasattr(PurchaseOrder, "is_deleted"):
            stmt = stmt.where(PurchaseOrder.is_deleted == False)  # noqa: E712
        return float(self._session.execute(stmt).scalar() or 0.0)

    def _sum_vendor_payments(self, company_id: str) -> float:
        stmt = select(func.coalesce(func.sum(VendorPayment.amount), 0.0)).where(
            VendorPayment.company_id == company_id
        )
        if hasattr(VendorPayment, "is_deleted"):
            stmt = stmt.where(VendorPayment.is_deleted == False)  # noqa: E712
        return float(self._session.execute(stmt).scalar() or 0.0)

    def _sum_vendor_bills(self, company_id: str) -> float:
        stmt = select(func.coalesce(func.sum(VendorBill.total_amount), 0.0)).where(
            VendorBill.company_id == company_id
        )
        if hasattr(VendorBill, "is_deleted"):
            stmt = stmt.where(VendorBill.is_deleted == False)  # noqa: E712
        return float(self._session.execute(stmt).scalar() or 0.0)

    def _sum_purchase_for_date(self, company_id: str, value: date) -> float:
        stmt = select(func.coalesce(func.sum(PurchaseOrder.total_amount), 0.0)).where(
            PurchaseOrder.company_id == company_id,
            PurchaseOrder.issue_date == value,
        )
        if hasattr(PurchaseOrder, "is_deleted"):
            stmt = stmt.where(PurchaseOrder.is_deleted == False)  # noqa: E712
        return float(self._session.execute(stmt).scalar() or 0.0)

    def _sum_vendor_bill_for_date(self, company_id: str, value: date) -> float:
        stmt = select(func.coalesce(func.sum(VendorBill.total_amount), 0.0)).where(
            VendorBill.company_id == company_id,
            VendorBill.bill_date == value,
        )
        if hasattr(VendorBill, "is_deleted"):
            stmt = stmt.where(VendorBill.is_deleted == False)  # noqa: E712
        return float(self._session.execute(stmt).scalar() or 0.0)

    def _inventory_value(self, company_id: str) -> float:
        stmt = select(
            func.coalesce(func.sum(Product.current_stock * Product.purchase_price), 0.0)
        ).where(Product.company_id == company_id)
        if hasattr(Product, "is_deleted"):
            stmt = stmt.where(Product.is_deleted == False)  # noqa: E712
        return float(self._session.execute(stmt).scalar() or 0.0)

    def _low_stock_count(self, company_id: str) -> int:
        stmt = select(func.count(Product.id)).where(
            Product.company_id == company_id,
            Product.track_inventory == True,  # noqa: E712
            Product.current_stock <= Product.reorder_level,
        )
        if hasattr(Product, "is_deleted"):
            stmt = stmt.where(Product.is_deleted == False)  # noqa: E712
        return self._session.execute(stmt).scalar() or 0

    def _monthly_invoice_totals(self, company_id: str) -> list[dict]:
        month_expr = func.strftime("%Y-%m", Invoice.invoice_date)
        stmt = (
            select(month_expr.label("month"), func.coalesce(func.sum(Invoice.grand_total), 0.0))
            .where(Invoice.company_id == company_id)
            .group_by(month_expr)
            .order_by(month_expr)
            .limit(12)
        )
        if hasattr(Invoice, "is_deleted"):
            stmt = stmt.where(Invoice.is_deleted == False)  # noqa: E712
        return [{"month": row[0], "value": float(row[1] or 0.0)} for row in self._session.execute(stmt).all()]

    def _monthly_purchase_totals(self, company_id: str) -> list[dict]:
        month_expr = func.strftime("%Y-%m", PurchaseOrder.issue_date)
        stmt = (
            select(month_expr.label("month"), func.coalesce(func.sum(PurchaseOrder.total_amount), 0.0))
            .where(PurchaseOrder.company_id == company_id)
            .group_by(month_expr)
            .order_by(month_expr)
            .limit(12)
        )
        if hasattr(PurchaseOrder, "is_deleted"):
            stmt = stmt.where(PurchaseOrder.is_deleted == False)  # noqa: E712
        return [{"month": row[0] or "Unscheduled", "value": float(row[1] or 0.0)} for row in self._session.execute(stmt).all()]

    def _top_customers(self, company_id: str) -> list[dict]:
        stmt = (
            select(Customer.name, func.coalesce(func.sum(Invoice.grand_total), 0.0))
            .join(Invoice, Invoice.customer_id == Customer.id)
            .where(Invoice.company_id == company_id)
            .group_by(Customer.name)
            .order_by(func.sum(Invoice.grand_total).desc())
            .limit(5)
        )
        if hasattr(Invoice, "is_deleted"):
            stmt = stmt.where(Invoice.is_deleted == False)  # noqa: E712
        return [{"name": row[0], "value": float(row[1] or 0.0)} for row in self._session.execute(stmt).all()]

    def _top_products(self, company_id: str) -> list[dict]:
        stmt = (
            select(Product.name, func.coalesce(func.sum(InvoiceItem.quantity), 0.0))
            .join(InvoiceItem, InvoiceItem.product_id == Product.id)
            .join(Invoice, Invoice.id == InvoiceItem.invoice_id)
            .where(
                Invoice.company_id == company_id,
                Product.company_id == company_id,
                InvoiceItem.product_id.is_not(None),
            )
            .group_by(Product.name)
            .order_by(func.sum(InvoiceItem.quantity).desc())
            .limit(5)
        )
        if hasattr(Invoice, "is_deleted"):
            stmt = stmt.where(Invoice.is_deleted == False)  # noqa: E712
        if hasattr(Product, "is_deleted"):
            stmt = stmt.where(Product.is_deleted == False)  # noqa: E712
        return [{"name": row[0], "value": float(row[1] or 0.0)} for row in self._session.execute(stmt).all()]

    def _monthly_profit_totals(self, company_id: str) -> list[dict]:
        month_expr = func.strftime("%Y-%m", Invoice.invoice_date)
        stmt = (
            select(
                month_expr.label("month"),
                func.coalesce(
                    func.sum(InvoiceItem.taxable_amount - (InvoiceItem.quantity * Product.purchase_price)),
                    0.0,
                ),
            )
            .join(InvoiceItem, InvoiceItem.invoice_id == Invoice.id)
            .join(Product, Product.id == InvoiceItem.product_id)
            .where(
                Invoice.company_id == company_id,
                Product.company_id == company_id,
                InvoiceItem.product_id.is_not(None),
            )
            .group_by(month_expr)
            .order_by(month_expr)
            .limit(12)
        )
        if hasattr(Invoice, "is_deleted"):
            stmt = stmt.where(Invoice.is_deleted == False)  # noqa: E712
        if hasattr(Product, "is_deleted"):
            stmt = stmt.where(Product.is_deleted == False)  # noqa: E712
        return [{"month": row[0], "value": float(row[1] or 0.0)} for row in self._session.execute(stmt).all()]

    def _monthly_cash_flow(self, company_id: str) -> list[dict]:
        month_expr = func.strftime("%Y-%m", Invoice.invoice_date)
        stmt = (
            select(month_expr.label("month"), func.coalesce(func.sum(Invoice.amount_paid), 0.0))
            .where(Invoice.company_id == company_id)
            .group_by(month_expr)
            .order_by(month_expr)
            .limit(12)
        )
        if hasattr(Invoice, "is_deleted"):
            stmt = stmt.where(Invoice.is_deleted == False)  # noqa: E712
        return [{"month": row[0], "value": float(row[1] or 0.0)} for row in self._session.execute(stmt).all()]

    def _low_stock_items(self, company_id: str) -> list[dict]:
        stmt = select(Product.name, Product.current_stock).where(
            Product.company_id == company_id,
            Product.track_inventory == True,  # noqa: E712
            Product.current_stock <= Product.reorder_level,
        ).order_by(Product.current_stock.asc())
        if hasattr(Product, "is_deleted"):
            stmt = stmt.where(Product.is_deleted == False)  # noqa: E712
        return [{"name": row[0], "stock": float(row[1])} for row in self._session.execute(stmt).all()]

    def _daily_distributions(self, company_id: str) -> dict:
        # Fetch daily revenue, profit, and pending
        date_expr = func.strftime("%Y-%m-%d", Invoice.invoice_date)
        
        # Revenue and Pending
        stmt1 = (
            select(
                date_expr,
                func.coalesce(func.sum(Invoice.grand_total), 0.0),
                func.coalesce(func.sum(Invoice.balance_due), 0.0)
            )
            .where(Invoice.company_id == company_id)
            .group_by(date_expr)
        )
        if hasattr(Invoice, "is_deleted"):
            stmt1 = stmt1.where(Invoice.is_deleted == False)  # noqa: E712
            
        rows1 = self._session.execute(stmt1).all()
        daily_revenue = [float(r[1]) for r in rows1]
        daily_pending = [float(r[2]) for r in rows1]

        # Profit
        stmt2 = (
            select(
                date_expr,
                func.coalesce(
                    func.sum(InvoiceItem.taxable_amount - (InvoiceItem.quantity * Product.purchase_price)),
                    0.0,
                )
            )
            .join(InvoiceItem, InvoiceItem.invoice_id == Invoice.id)
            .join(Product, Product.id == InvoiceItem.product_id)
            .where(
                Invoice.company_id == company_id,
                Product.company_id == company_id,
                InvoiceItem.product_id.is_not(None),
            )
            .group_by(date_expr)
        )
        if hasattr(Invoice, "is_deleted"):
            stmt2 = stmt2.where(Invoice.is_deleted == False)  # noqa: E712
        if hasattr(Product, "is_deleted"):
            stmt2 = stmt2.where(Product.is_deleted == False)  # noqa: E712
            
        rows2 = self._session.execute(stmt2).all()
        daily_profit = [float(r[1]) for r in rows2]
        
        return {
            "revenue": daily_revenue,
            "profit": daily_profit,
            "pending": daily_pending
        }

    def _transaction_history(self, model, date_col, val_col, company_id: str) -> list[dict]:
        stmt = select(date_col, val_col).where(
            model.company_id == company_id,
            date_col.is_not(None)
        ).order_by(date_col.asc())
        
        if hasattr(model, "is_deleted"):
            stmt = stmt.where(model.is_deleted == False)  # noqa: E712
            
        return [{"date": str(row[0]), "value": float(row[1])} for row in self._session.execute(stmt).all()]

    def _growth_series(self, company_id: str) -> dict:
        def _get_dates(model):
            # Using created_at if available to plot growth over time
            if not hasattr(model, "created_at"):
                return []
            stmt = select(func.strftime("%Y-%m-%d", model.created_at)).where(
                model.company_id == company_id,
                model.created_at.is_not(None)
            ).order_by(model.created_at.asc())
            if hasattr(model, "is_deleted"):
                stmt = stmt.where(model.is_deleted == False)  # noqa: E712
            return [str(row[0]) for row in self._session.execute(stmt).all()]
            
        return {
            "invoices": _get_dates(Invoice),
            "customers": _get_dates(Customer),
            "vendors": _get_dates(Vendor),
            "products": _get_dates(Product),
        }
