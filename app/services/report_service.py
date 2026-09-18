"""
ZenithX ERP - Report Service
"""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import func

from app.database.session import DatabaseSession
from app.models.customer import Customer
from app.models.invoice import Invoice, InvoiceStatus, InvoiceType
from app.models.inventory import VendorBill, InventoryItem, VendorPayment
from app.models.vendor import Vendor
from app.models.product import Product
from app.models.invoice import Payment
from app.models.inventory import VendorReturn, VendorReturnItem


class ReportService:
    """Company-isolated financial reporting and analytics queries."""

    def __init__(self, db_session: DatabaseSession):
        self._db = db_session

    def get_sales_register(self, company_id: str, start_date: date, end_date: date) -> list[dict[str, Any]]:
        """Return GST sales register rows for the selected date range."""
        with self._db.session() as session:
            rows = (
                session.query(Invoice, Customer)
                .join(Customer, Invoice.customer_id == Customer.id)
                .filter(Invoice.company_id == company_id)
                .filter(Invoice.invoice_date.between(start_date, end_date))
                .order_by(Invoice.invoice_date.asc(), Invoice.invoice_number.asc())
                .all()
            )

            return [
                {
                    "invoice_number": invoice.invoice_number,
                    "invoice_date": invoice.invoice_date,
                    "customer_name": customer.name,
                    "gstin": customer.gstin or "",
                    "subtotal": float(invoice.subtotal or 0),
                    "cgst_amount": float(invoice.cgst_total or 0),
                    "sgst_amount": float(invoice.sgst_total or 0),
                    "igst_amount": float(invoice.igst_total or 0),
                    "grand_total": float(invoice.grand_total or 0),
                    "status": invoice.status,
                }
                for invoice, customer in rows
            ]

    def get_purchase_register(self, company_id: str, start_date: date, end_date: date) -> list[dict[str, Any]]:
        """Return GST purchase register (vendor bills) for the selected date range."""
        from app.models.company import Company
        from app.services.gst_service import GSTService
        with self._db.session() as session:
            rows = (
                session.query(VendorBill, Vendor, Company)
                .join(Vendor, VendorBill.vendor_id == Vendor.id)
                .join(Company, VendorBill.company_id == Company.id)
                .filter(VendorBill.company_id == company_id)
                .filter(VendorBill.bill_date.between(start_date, end_date))
                .order_by(VendorBill.bill_date.asc(), VendorBill.bill_number.asc())
                .all()
            )

            results = []
            for bill, vendor, company in rows:
                vendor_gstin = bill.supplier_gstin or getattr(vendor, "gstin", "") or ""
                company_gstin = company.gstin or ""
                is_inter_state = GSTService.is_inter_state_supply(company_gstin, vendor_gstin)
                tax_amount = float(bill.tax_amount or 0)
                
                if is_inter_state:
                    igst = tax_amount
                    cgst = 0.0
                    sgst = 0.0
                else:
                    cgst = round(tax_amount / 2, 2)
                    sgst = round(tax_amount - cgst, 2)
                    igst = 0.0

                results.append({
                    "bill_number": bill.bill_number,
                    "bill_date": bill.bill_date,
                    "vendor_name": vendor.name,
                    "gstin": vendor_gstin,
                    "taxable_amount": float(bill.taxable_amount or 0),
                    "tax_amount": tax_amount,
                    "cgst_amount": cgst,
                    "sgst_amount": sgst,
                    "igst_amount": igst,
                    "total_amount": float(bill.total_amount or 0),
                    "status": bill.status,
                })
            return results

    def get_return_report(self, company_id: str, start_date: date, end_date: date) -> list[dict[str, Any]]:
        """Return returns (credit/debit notes) for the selected date range."""
        with self._db.session() as session:
            rows = (
                session.query(Invoice, Customer)
                .join(Customer, Invoice.customer_id == Customer.id)
                .filter(Invoice.company_id == company_id)
                .filter(Invoice.invoice_date.between(start_date, end_date))
                .filter(Invoice.invoice_type.in_([InvoiceType.CREDIT_NOTE, InvoiceType.DEBIT_NOTE]))
                .order_by(Invoice.invoice_date.asc(), Invoice.invoice_number.asc())
                .all()
            )

            results = []
            for invoice, customer in rows:
                results.append({
                    "invoice_number": invoice.invoice_number,
                    "invoice_date": invoice.invoice_date,
                    "party_name": customer.name,
                    "gstin": customer.gstin or "",
                    "subtotal": float(invoice.subtotal or 0),
                    "cgst_amount": float(invoice.cgst_total or 0),
                    "sgst_amount": float(invoice.sgst_total or 0),
                    "igst_amount": float(invoice.igst_total or 0),
                    "grand_total": float(invoice.grand_total or 0),
                    "status": invoice.status,
                    "type": invoice.invoice_type.name,
                })
            
            # Purchase Returns
            v_rows = (
                session.query(VendorReturn, Vendor)
                .join(Vendor, VendorReturn.vendor_id == Vendor.id)
                .filter(VendorReturn.company_id == company_id)
                .filter(VendorReturn.return_date.between(start_date, end_date))
                .order_by(VendorReturn.return_date.asc(), VendorReturn.return_number.asc())
                .all()
            )
            for vreturn, vendor in v_rows:
                results.append({
                    "invoice_number": vreturn.return_number,
                    "invoice_date": vreturn.return_date,
                    "party_name": vendor.name,
                    "gstin": getattr(vendor, "gstin", "") or "",
                    "subtotal": float(vreturn.total_amount or 0),
                    "cgst_amount": 0.0,
                    "sgst_amount": 0.0,
                    "igst_amount": 0.0,
                    "grand_total": float(vreturn.total_amount or 0),
                    "status": vreturn.status,
                    "type": "PURCHASE_RETURN",
                })
            
            results.sort(key=lambda x: (x["invoice_date"], x["invoice_number"]))
            return results

    def get_stock_report(self, company_id: str) -> list[dict[str, Any]]:
        """Return current inventory stock levels."""
        with self._db.session() as session:
            rows = (
                session.query(InventoryItem, Product)
                .join(Product, InventoryItem.product_id == Product.id)
                .filter(InventoryItem.company_id == company_id)
                .all()
            )

            return [
                {
                    "product_name": product.name,
                    "sku": getattr(product, "sku", "") or getattr(product, "item_code", "") or "",
                    "uom": getattr(product, "unit_of_measure", "Nos") or "Nos",
                    "quantity_on_hand": float(item.quantity_on_hand or 0),
                    "reorder_level": float(item.reorder_level or 0),
                    "status": "Low Stock" if float(item.quantity_on_hand or 0) <= float(item.reorder_level or 0) else "In Stock",
                    "value": float(item.quantity_on_hand or 0) * float(getattr(product, "unit_price", getattr(product, "purchase_price", 0)) or 0),
                }
                for item, product in rows
            ]

    def get_payment_summary(self, company_id: str, start_date: date, end_date: date) -> list[dict[str, Any]]:
        """Return customer and vendor payments for the selected date range."""
        with self._db.session() as session:
            # Customer payments
            cp_rows = (
                session.query(Payment, Invoice, Customer)
                .join(Invoice, Payment.invoice_id == Invoice.id)
                .join(Customer, Invoice.customer_id == Customer.id)
                .filter(Payment.company_id == company_id)
                .filter(Payment.payment_date.between(start_date, end_date))
                .all()
            )
            
            # Vendor payments
            vp_rows = (
                session.query(VendorPayment, Vendor)
                .join(Vendor, VendorPayment.vendor_id == Vendor.id)
                .filter(VendorPayment.company_id == company_id)
                .filter(VendorPayment.payment_date.between(start_date, end_date))
                .all()
            )

            results = []
            for payment, invoice, customer in cp_rows:
                results.append({
                    "date": payment.payment_date,
                    "document_number": invoice.invoice_number,
                    "party_name": customer.name,
                    "type": "Customer Receipt",
                    "method": payment.payment_method.name if hasattr(payment.payment_method, "name") else str(payment.payment_method),
                    "amount": float(payment.amount or 0),
                    "reference": payment.reference_number or "",
                })
                
            for vpayment, vendor in vp_rows:
                # Get bill number if available, but VendorPayment might not always be linked to a single bill
                results.append({
                    "date": vpayment.payment_date,
                    "document_number": getattr(vpayment.vendor_bill, "bill_number", "") if vpayment.vendor_bill else "",
                    "party_name": vendor.name,
                    "type": "Vendor Payment",
                    "method": str(vpayment.payment_method).upper(),
                    "amount": float(vpayment.amount or 0),
                    "reference": vpayment.reference_number or "",
                })
                
            # Sort chronologically
            results.sort(key=lambda x: (x["date"], x["party_name"]))
            return results

    def get_gst_report(self, company_id: str, start_date: date, end_date: date) -> list[dict[str, Any]]:
        """Return detailed GST transactions for both sales and purchases."""
        sales = self.get_sales_register(company_id, start_date, end_date)
        purchases = self.get_purchase_register(company_id, start_date, end_date)
        
        results = []
        for s in sales:
            results.append({
                "date": s["invoice_date"],
                "document_number": s["invoice_number"],
                "party_name": s["customer_name"],
                "gstin": s["gstin"],
                "type": "Sales",
                "taxable_value": s["subtotal"],
                "total_gst": s["cgst_amount"] + s["sgst_amount"] + s["igst_amount"],
                "cgst": s["cgst_amount"],
                "sgst": s["sgst_amount"],
                "igst": s["igst_amount"],
            })
            
        for p in purchases:
            results.append({
                "date": p["bill_date"],
                "document_number": p["bill_number"],
                "party_name": p["vendor_name"],
                "gstin": p["gstin"],
                "type": "Purchase",
                "taxable_value": p["taxable_amount"],
                "total_gst": p["tax_amount"],
                "cgst": p["cgst_amount"],
                "sgst": p["sgst_amount"],
                "igst": p["igst_amount"],
            })
            
        results.sort(key=lambda x: (x["date"], x["document_number"]))
        return results

    def get_tax_summary(self, company_id: str, start_date: date, end_date: date) -> dict[str, Any]:
        """Return aggregated GST totals for sales and purchases for the selected date range."""
        with self._db.session() as session:
            sales_result = (
                session.query(
                    func.sum(Invoice.subtotal).label("total_taxable"),
                    func.sum(Invoice.cgst_total).label("total_cgst"),
                    func.sum(Invoice.sgst_total).label("total_sgst"),
                    func.sum(Invoice.igst_total).label("total_igst"),
                    func.sum(Invoice.grand_total).label("total_invoice_value"),
                )
                .filter(
                    Invoice.company_id == company_id,
                    Invoice.invoice_date.between(start_date, end_date),
                    Invoice.status != InvoiceStatus.CANCELLED,
                )
                .first()
            )
            
            purchase_result = (
                session.query(
                    func.sum(VendorBill.taxable_amount).label("total_taxable"),
                    func.sum(VendorBill.tax_amount).label("total_tax"),
                    func.sum(VendorBill.total_amount).label("total_bill_value"),
                )
                .filter(
                    VendorBill.company_id == company_id,
                    VendorBill.bill_date.between(start_date, end_date),
                    VendorBill.status != "cancelled",
                )
                .first()
            )

            s_taxable = float(sales_result.total_taxable or 0) if sales_result else 0.0
            s_cgst = float(sales_result.total_cgst or 0) if sales_result else 0.0
            s_sgst = float(sales_result.total_sgst or 0) if sales_result else 0.0
            s_igst = float(sales_result.total_igst or 0) if sales_result else 0.0
            s_tax = s_cgst + s_sgst + s_igst
            s_total = float(sales_result.total_invoice_value or 0) if sales_result else 0.0
            
            p_taxable = float(purchase_result.total_taxable or 0) if purchase_result else 0.0
            p_tax = float(purchase_result.total_tax or 0) if purchase_result else 0.0
            p_total = float(purchase_result.total_bill_value or 0) if purchase_result else 0.0

            return {
                "sales": {
                    "taxable": s_taxable,
                    "tax": s_tax,
                    "cgst": s_cgst,
                    "sgst": s_sgst,
                    "igst": s_igst,
                    "total": s_total,
                },
                "purchases": {
                    "taxable": p_taxable,
                    "tax": p_tax,
                    "total": p_total,
                },
                "overall": {
                    "total_taxable": s_taxable + p_taxable,
                    "total_tax": s_tax + p_tax,
                    "net_tax_liability": s_tax - p_tax,
                }
            }
