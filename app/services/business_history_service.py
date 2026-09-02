"""
ZenithX ERP - Business history and ledger queries.

Read-only service for customer, vendor, and inventory history surfaces.
It deliberately derives ledgers from the real transactional tables so the
UI never maintains a second copy of business history.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.config.app_config import AppConfig
from app.database.session import DatabaseSession
from app.models.customer import Customer
from app.models.inventory import InventoryItem, PurchaseOrder, StockTransaction, VendorBill, VendorPayment
from app.models.invoice import Invoice, InvoiceItem, Payment
from app.models.product import Product
from app.models.quotation import Quotation
from app.models.vendor import Vendor


class BusinessHistoryService:
    """Provides live ledger/history reports from SQLite business records."""

    def __init__(self, db_session: DatabaseSession):
        self._db = db_session

    def customer_history(self, company_id: str, customer_id: str) -> dict[str, Any]:
        with self._db.session() as session:
            customer = session.get(Customer, customer_id)
            if not customer or customer.company_id != company_id:
                raise ValueError("Customer not found for the active company.")

            invoices = session.execute(
                select(Invoice)
                .where(
                    Invoice.company_id == company_id,
                    Invoice.customer_id == customer_id,
                    Invoice.is_deleted == False,
                )
                .options(joinedload(Invoice.payments))
                .order_by(Invoice.invoice_date, Invoice.invoice_number)
            ).unique().scalars().all()
            quotations = session.execute(
                select(Quotation)
                .where(
                    Quotation.company_id == company_id,
                    Quotation.customer_id == customer_id,
                    Quotation.is_deleted == False,
                )
                .order_by(Quotation.document_date, Quotation.document_number)
            ).scalars().all()

            ledger = []
            balance = float(getattr(customer, "opening_balance", 0) or 0)
            if balance:
                ledger.append(self._ledger_row("Opening Balance", None, "Opening", balance, 0.0, balance))

            invoice_rows = []
            payment_rows = []
            today = date.today()
            ageing = {"current": 0.0, "1-30": 0.0, "31-60": 0.0, "61-90": 0.0, "90+": 0.0}

            for invoice in invoices:
                total = float(invoice.grand_total or 0)
                paid = float(invoice.amount_paid or 0)
                due = float(invoice.balance_due or 0)
                balance += total
                ledger.append(self._ledger_row(invoice.invoice_number, invoice.invoice_date, "Invoice", total, 0.0, balance))
                invoice_rows.append({
                    "date": invoice.invoice_date,
                    "number": invoice.invoice_number,
                    "status": invoice.status.value,
                    "total": total,
                    "paid": paid,
                    "balance_due": due,
                    "due_date": invoice.due_date,
                })
                if due > 0:
                    self._add_ageing(ageing, due, today, invoice.due_date or invoice.invoice_date)

                for payment in sorted(invoice.payments, key=lambda item: item.payment_date):
                    amount = float(payment.amount or 0)
                    balance -= amount
                    ledger.append(
                        self._ledger_row(
                            payment.reference_number or invoice.invoice_number,
                            payment.payment_date,
                            "Payment",
                            0.0,
                            amount,
                            balance,
                        )
                    )
                    payment_rows.append({
                        "date": payment.payment_date,
                        "invoice": invoice.invoice_number,
                        "method": payment.payment_method.value,
                        "reference": payment.reference_number or "",
                        "amount": amount,
                    })

            outstanding = sum(float(invoice.balance_due or 0) for invoice in invoices)
            quotation_rows = [
                {
                    "date": quotation.document_date,
                    "number": quotation.document_number,
                    "status": quotation.status.value,
                    "valid_until": quotation.valid_until,
                    "total": float(quotation.grand_total or 0),
                }
                for quotation in quotations
            ]
            return {
                "title": f"{customer.name} - Customer Ledger",
                "summary": {
                    "customer": customer.name,
                    "opening_balance": float(getattr(customer, "opening_balance", 0) or 0),
                    "invoice_total": sum(float(invoice.grand_total or 0) for invoice in invoices),
                    "payment_total": sum(row["amount"] for row in payment_rows),
                    "outstanding": outstanding,
                },
                "ledger": ledger,
                "statement": ledger,
                "transactions": ledger,
                "ageing": [{"bucket": key, "amount": value} for key, value in ageing.items()],
                "outstanding": [row for row in invoice_rows if row["balance_due"] > 0],
                "invoices": invoice_rows,
                "quotations": quotation_rows,
                "payments": payment_rows,
            }

    def vendor_history(self, company_id: str, vendor_id: str) -> dict[str, Any]:
        with self._db.session() as session:
            vendor = session.get(Vendor, vendor_id)
            if not vendor or vendor.company_id != company_id:
                raise ValueError("Vendor not found for the active company.")

            purchase_orders = session.execute(
                select(PurchaseOrder)
                .where(
                    PurchaseOrder.company_id == company_id,
                    PurchaseOrder.vendor_id == vendor_id,
                    PurchaseOrder.is_deleted == False,
                )
                .options(joinedload(PurchaseOrder.items))
                .order_by(PurchaseOrder.issue_date, PurchaseOrder.po_number)
            ).unique().scalars().all()
            payments = session.execute(
                select(VendorPayment)
                .where(
                    VendorPayment.company_id == company_id,
                    VendorPayment.vendor_id == vendor_id,
                    VendorPayment.is_deleted == False,
                )
                .order_by(VendorPayment.payment_date)
            ).scalars().all()
            vendor_bills = session.execute(
                select(VendorBill)
                .where(
                    VendorBill.company_id == company_id,
                    VendorBill.vendor_id == vendor_id,
                    VendorBill.is_deleted == False,
                )
                .order_by(VendorBill.bill_date, VendorBill.bill_number)
            ).scalars().all()

            ledger = []
            balance = float(getattr(vendor, "opening_balance", 0) or 0)
            if balance:
                ledger.append(self._ledger_row("Opening Balance", None, "Opening", 0.0, balance, balance))

            purchase_rows = []
            for po in purchase_orders:
                amount = float(po.total_amount or 0)
                balance += amount
                ledger.append(self._ledger_row(po.po_number, po.issue_date, "Purchase", 0.0, amount, balance))
                purchase_rows.append({
                    "date": po.issue_date,
                    "number": po.po_number,
                    "status": po.status.value,
                    "items": len(po.items),
                    "amount": amount,
                })
            for bill in vendor_bills:
                amount = float(bill.total_amount or 0)
                balance += amount
                ledger.append(self._ledger_row(bill.bill_number, bill.bill_date, "Vendor Bill", 0.0, amount, balance))
                purchase_rows.append({
                    "date": bill.bill_date,
                    "number": bill.bill_number,
                    "status": "received",
                    "items": len(bill.items),
                    "amount": amount,
                })

            payment_rows = []
            for payment in payments:
                amount = float(payment.amount or 0)
                balance -= amount
                ledger.append(
                    self._ledger_row(
                        payment.reference_number or "Vendor Payment",
                        payment.payment_date,
                        "Payment",
                        amount,
                        0.0,
                        balance,
                    )
                )
                payment_rows.append({
                    "date": payment.payment_date,
                    "method": payment.payment_method,
                    "reference": payment.reference_number or "",
                    "amount": amount,
                    "notes": payment.notes or "",
                })

            outstanding = float(getattr(vendor, "opening_balance", 0) or 0) + sum(row["amount"] for row in purchase_rows) - sum(row["amount"] for row in payment_rows)
            return {
                "title": f"{vendor.name} - Vendor Ledger",
                "summary": {
                    "vendor": vendor.name,
                    "opening_balance": float(getattr(vendor, "opening_balance", 0) or 0),
                    "purchase_total": sum(row["amount"] for row in purchase_rows),
                    "payment_total": sum(row["amount"] for row in payment_rows),
                    "outstanding": outstanding,
                },
                "ledger": ledger,
                "statement": ledger,
                "purchases": purchase_rows,
                "outstanding": purchase_rows,
                "payments": payment_rows,
            }

    def record_vendor_payment(self, company_id: str, vendor_id: str, data: dict[str, Any]) -> VendorPayment:
        amount = float(data.get("amount") or 0)
        if amount <= 0:
            raise ValueError("Vendor payment amount must be greater than zero.")
        with self._db.session() as session:
            vendor = session.get(Vendor, vendor_id)
            if not vendor or vendor.company_id != company_id:
                raise ValueError("Vendor not found for the active company.")
            payment = VendorPayment(
                company_id=company_id,
                vendor_id=vendor_id,
                purchase_order_id=data.get("purchase_order_id"),
                payment_date=data.get("payment_date") or date.today(),
                amount=amount,
                payment_method=data.get("payment_method") or "bank_transfer",
                reference_number=data.get("reference_number"),
                notes=data.get("notes"),
            )
            session.add(payment)
            session.flush()
            session.refresh(payment)
            return payment

    def product_inventory_history(self, company_id: str, product_id: str) -> dict[str, Any]:
        with self._db.session() as session:
            product = session.get(Product, product_id)
            if not product or product.company_id != company_id:
                raise ValueError("Product not found for the active company.")

            transactions = session.execute(
                select(StockTransaction)
                .join(InventoryItem, StockTransaction.inventory_item_id == InventoryItem.id)
                .where(
                    StockTransaction.company_id == company_id,
                    InventoryItem.product_id == product_id,
                    StockTransaction.is_deleted == False,
                )
                .options(joinedload(StockTransaction.inventory_item).joinedload(InventoryItem.warehouse))
                .order_by(StockTransaction.transaction_date.desc())
            ).scalars().all()

            rows = []
            for txn in transactions:
                item = txn.inventory_item
                rows.append({
                    "date": txn.transaction_date,
                    "type": txn.transaction_type.value,
                    "quantity": float(txn.quantity or 0),
                    "warehouse": item.warehouse.name if item and item.warehouse else "Main Warehouse",
                    "reference": txn.reference_id or "",
                    "notes": txn.notes or "",
                })

            return {
                "title": f"{product.name} - Stock History",
                "summary": {
                    "product": product.name,
                    "sku": product.sku or "",
                    "current_stock": float(product.current_stock or 0),
                    "reorder_level": float(product.reorder_level or 0),
                    "stock_value": float(product.current_stock or 0) * float(product.purchase_price or 0),
                },
                "history": rows,
                "movements": rows,
            }

    def inventory_summary(self, company_id: str) -> dict[str, Any]:
        with self._db.session() as session:
            products = session.execute(
                select(Product).where(Product.company_id == company_id, Product.is_deleted == False)
            ).scalars().all()

            low_stock = [
                {
                    "name": product.name,
                    "sku": product.sku or "",
                    "current_stock": float(product.current_stock or 0),
                    "reorder_level": float(product.reorder_level or 0),
                    "stock_value": float(product.current_stock or 0) * float(product.purchase_price or 0),
                }
                for product in products
                if float(product.reorder_level or 0) > 0 and float(product.current_stock or 0) <= float(product.reorder_level or 0)
            ]

            sales_rows = session.execute(
                select(InvoiceItem.product_id, func.coalesce(func.sum(InvoiceItem.quantity), 0.0))
                .join(Invoice, InvoiceItem.invoice_id == Invoice.id)
                .where(
                    Invoice.company_id == company_id,
                    Invoice.is_deleted == False,
                    InvoiceItem.product_id.is_not(None),
                )
                .group_by(InvoiceItem.product_id)
            ).all()
            sold_by_product = {product_id: float(quantity or 0) for product_id, quantity in sales_rows}

            product_by_id = {product.id: product for product in products}
            ranked = sorted(sold_by_product.items(), key=lambda item: item[1], reverse=True)
            fast = [self._product_rank_row(product_by_id.get(pid), qty) for pid, qty in ranked[:10] if product_by_id.get(pid)]
            slow = [self._product_rank_row(product_by_id.get(pid), qty) for pid, qty in ranked[-10:] if product_by_id.get(pid)]
            dead = [
                {
                    "name": product.name,
                    "sku": product.sku or "",
                    "current_stock": float(product.current_stock or 0),
                    "sold_quantity": 0.0,
                    "stock_value": float(product.current_stock or 0) * float(product.purchase_price or 0),
                }
                for product in products
                if product.id not in sold_by_product and float(product.current_stock or 0) > 0
            ]

            valuation = sum(float(product.current_stock or 0) * float(product.purchase_price or 0) for product in products)
            return {
                "title": "Inventory Summary",
                "summary": {
                    "products": len(products),
                    "low_stock": len(low_stock),
                    "stock_valuation": valuation,
                    "fast_moving": len(fast),
                    "slow_moving": len(slow),
                    "dead_stock": len(dead),
                },
                "low_stock": low_stock,
                "valuation": [{"metric": "Stock Valuation", "amount": valuation}],
                "fast_moving": fast,
                "slow_moving": slow,
                "dead_stock": dead,
            }

    def create_barcode_pdf(self, company_id: str, product_id: str) -> Path:
        with self._db.session() as session:
            product = session.get(Product, product_id)
            if not product or product.company_id != company_id:
                raise ValueError("Product not found for the active company.")
            barcode_value = product.barcode or product.sku or product.id[:12]
            name = product.name
            sku = product.sku or ""

        exports_dir = AppConfig.get_instance().paths.exports_dir
        exports_dir.mkdir(parents=True, exist_ok=True)
        path = exports_dir / f"barcode_{barcode_value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

        from reportlab.graphics.barcode import code128
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas

        pdf = canvas.Canvas(str(path), pagesize=A4)
        width, height = A4
        pdf.setFont("Helvetica-Bold", 14)
        pdf.drawString(48, height - 64, name[:60])
        pdf.setFont("Helvetica", 10)
        pdf.drawString(48, height - 82, f"SKU: {sku}  Barcode: {barcode_value}")
        barcode = code128.Code128(barcode_value, barHeight=44, barWidth=1.2)
        barcode.drawOn(pdf, 48, height - 150)
        pdf.showPage()
        pdf.save()
        return path

    @staticmethod
    def _ledger_row(reference: str, row_date: Any, entry_type: str, debit: float, credit: float, balance: float) -> dict[str, Any]:
        return {
            "date": row_date,
            "reference": reference,
            "type": entry_type,
            "debit": round(float(debit or 0), 2),
            "credit": round(float(credit or 0), 2),
            "balance": round(float(balance or 0), 2),
        }

    @staticmethod
    def _add_ageing(ageing: dict[str, float], amount: float, today: date, due_date: date) -> None:
        days = (today - due_date).days
        if days <= 0:
            ageing["current"] += amount
        elif days <= 30:
            ageing["1-30"] += amount
        elif days <= 60:
            ageing["31-60"] += amount
        elif days <= 90:
            ageing["61-90"] += amount
        else:
            ageing["90+"] += amount

    @staticmethod
    def _product_rank_row(product: Product, quantity: float) -> dict[str, Any]:
        return {
            "name": product.name,
            "sku": product.sku or "",
            "current_stock": float(product.current_stock or 0),
            "sold_quantity": float(quantity or 0),
            "stock_value": float(product.current_stock or 0) * float(product.purchase_price or 0),
        }
