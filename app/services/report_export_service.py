from datetime import date
from typing import Any, List, Optional
import io
import csv
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
from sqlalchemy.orm import joinedload

from app.database.session import DatabaseSession
from app.models.company import Company
from app.models.invoice import Invoice, InvoiceItem, InvoiceType, InvoiceStatus, SalesReturn, SalesReturnItem
from app.models.inventory import VendorBill, VendorBillItem, VendorReturn, VendorReturnItem
from app.api.schemas.report_export import (
    ReportExportResponse,
    ReportExportBill,
    ReportExportItem,
    ReportExportSummaryRow,
    TaxSummaryRow
)

class ReportExportService:
    def __init__(self, db_session: DatabaseSession):
        self._db = db_session

    def get_export_data(self, report_type: str, company_id: str, start_date: date, end_date: date) -> ReportExportResponse:
        with self._db.session() as session:
            company = session.query(Company).filter(Company.id == company_id).first()
            if not company:
                raise ValueError("Company not found")

            # Determine response metadata
            res = ReportExportResponse(
                company_name=company.name,
                report_type=self._format_report_type(report_type),
                period_from=start_date.strftime("%d/%m/%Y"),
                period_to=end_date.strftime("%d/%m/%Y"),
                is_product_level=False
            )

            # Route by report type
            if report_type == "sales_register":
                res.is_product_level = True
                res.bills = self._get_sales_register_data(session, company_id, start_date, end_date)
            elif report_type == "purchase_register":
                res.is_product_level = True
                res.bills = self._get_purchase_register_data(session, company_id, start_date, end_date)
            elif report_type == "sales_return":
                res.is_product_level = True
                res.bills = self._get_sales_return_data(session, company_id, start_date, end_date)
            elif report_type == "vendor_return":
                res.is_product_level = True
                res.bills = self._get_vendor_return_data(session, company_id, start_date, end_date)
            else:
                # E.g., gst_report, payment_summary, stock_report
                from app.services.report_service import ReportService
                report_service = ReportService(self._db)
                
                res.is_product_level = False
                res.summary_rows = []
                
                if report_type == "payment_summary":
                    res.summary_headers = ["Date", "Party Name", "Document No", "Type", "Method", "Reference", "Amount"]
                    data = report_service.get_payment_summary(company_id, start_date, end_date)
                    for d in data:
                        res.summary_rows.append(ReportExportSummaryRow(
                            date=d["date"].strftime("%d/%m/%Y") if isinstance(d["date"], date) else d["date"],
                            party_name=d["party_name"],
                            transaction_no=d["document_number"],
                            description=d["type"],
                            amount=float(d["amount"]),
                            extra={"method": d["method"], "reference": d["reference"]}
                        ))
                elif report_type == "gst_report":
                    res.summary_headers = ["Date", "Document No", "Party Name", "Type", "Taxable Amount", "Tax Amount", "CGST", "SGST", "IGST", "Total GST"]
                    data = report_service.get_gst_report(company_id, start_date, end_date)
                    for d in data:
                        res.summary_rows.append(ReportExportSummaryRow(
                            date=d["date"].strftime("%d/%m/%Y") if isinstance(d["date"], date) else d["date"],
                            transaction_no=d["document_number"],
                            party_name=d["party_name"],
                            amount=float(d["taxable_value"]),
                            tax_amount=float(d["total_gst"]),
                            extra={
                                "type": d["type"], 
                                "cgst": float(d["cgst"]), "sgst": float(d["sgst"]), "igst": float(d["igst"])
                            }
                        ))
                elif report_type == "stock_report":
                    res.summary_headers = ["Product Name", "SKU", "UOM", "Qty On Hand", "Reorder Level", "Status", "Value"]
                    data = report_service.get_stock_report(company_id)
                    for d in data:
                        res.summary_rows.append(ReportExportSummaryRow(
                            description=d["product_name"],
                            extra={
                                "sku": d["sku"], "uom": d["uom"], 
                                "quantity_on_hand": float(d["quantity_on_hand"]), 
                                "reorder_level": float(d["reorder_level"]),
                                "status": d["status"],
                                "value": float(d["value"])
                            }
                        ))
                else:
                    res.summary_headers = ["Information"]
                    res.summary_rows.append(ReportExportSummaryRow(description="Report type not supported for detail export yet."))

            # Compute Tax Summary if product level
            if res.is_product_level and res.bills:
                tax_summary_dict = {}
                for bill in res.bills:
                    for item in bill.items:
                        rate = item.tax_rate or 0.0
                        if rate not in tax_summary_dict:
                            tax_summary_dict[rate] = {
                                "taxable_amount": 0.0,
                                "total_tax": 0.0
                            }
                        
                        tax_summary_dict[rate]["taxable_amount"] += getattr(item, "taxable_amount", 0.0) or 0.0
                        tax_summary_dict[rate]["total_tax"] += getattr(item, "tax", 0.0) or 0.0
                        
                res.tax_summary = []
                for rate, tdata in sorted(tax_summary_dict.items()):
                    if tdata["taxable_amount"] > 0 or tdata["total_tax"] > 0:
                        res.tax_summary.append(TaxSummaryRow(
                            tax_rate=rate,
                            taxable_amount=tdata["taxable_amount"],
                            total_tax=tdata["total_tax"]
                        ))

            return res

    def _format_report_type(self, rt: str) -> str:
        return rt.replace("_", " ").title()

    def _get_sales_register_data(self, session, company_id: str, start_date: date, end_date: date) -> List[ReportExportBill]:
        invoices = (
            session.query(Invoice)
            .options(joinedload(Invoice.customer), joinedload(Invoice.items).joinedload(InvoiceItem.product))
            .filter(Invoice.company_id == company_id)
            .filter(Invoice.invoice_date.between(start_date, end_date))
            .filter(Invoice.invoice_type == InvoiceType.TAX_INVOICE)
            .order_by(Invoice.invoice_date.asc(), Invoice.invoice_number.asc())
            .all()
        )
        
        bills = []
        for inv in invoices:
            items = []
            for it in inv.items:
                items.append(ReportExportItem(
                    date=inv.invoice_date.strftime("%d/%m/%Y"),
                    bill_no=inv.invoice_number,
                    party_name=inv.customer.name if inv.customer else "N/A",
                    product=it.product.name if it.product else it.description,
                    qty=float(it.quantity),
                    uom=it.unit,
                    rate=float(it.rate),
                    tax_rate=float(it.tax_rate),
                    taxable_amount=float(it.taxable_amount),
                    tax=float(it.cgst_amount + it.sgst_amount + it.igst_amount + it.cess_amount),
                    discount=float(it.discount_amount),
                    amount=float(it.taxable_amount),
                    total=float(it.total)
                ))
            
            bills.append(ReportExportBill(
                bill_number=inv.invoice_number,
                bill_date=inv.invoice_date.strftime("%d/%m/%Y"),
                due_date=inv.due_date.strftime("%d/%m/%Y") if inv.due_date else None,
                party_name=inv.customer.name if inv.customer else "N/A",
                party_label="Billed To",
                gstin=inv.customer.gstin if inv.customer and hasattr(inv.customer, 'gstin') else None,
                subtotal=float(inv.subtotal),
                discount=float(inv.discount_amount),
                tax_total=float(inv.cgst_total + inv.sgst_total + inv.igst_total + inv.cess_total),
                round_off=float(inv.round_off),
                grand_total=float(inv.grand_total),
                amount_paid=float(inv.amount_paid),
                balance_due=float(inv.balance_due),
                items=items
            ))
        return bills

    def _get_purchase_register_data(self, session, company_id: str, start_date: date, end_date: date) -> List[ReportExportBill]:
        bills_db = (
            session.query(VendorBill)
            .options(joinedload(VendorBill.vendor), joinedload(VendorBill.items).joinedload(VendorBillItem.product))
            .filter(VendorBill.company_id == company_id)
            .filter(VendorBill.bill_date.between(start_date, end_date))
            .order_by(VendorBill.bill_date.asc(), VendorBill.bill_number.asc())
            .all()
        )
        
        bills = []
        for vbill in bills_db:
            items = []
            for it in vbill.items:
                items.append(ReportExportItem(
                    date=vbill.bill_date.strftime("%d/%m/%Y"),
                    bill_no=vbill.bill_number,
                    party_name=vbill.vendor.name if vbill.vendor else "N/A",
                    product=it.product.name if it.product else it.description,
                    qty=float(it.quantity),
                    uom=it.uom,
                    rate=float(it.purchase_cost),
                    tax_rate=float(it.tax_rate),
                    taxable_amount=float(it.purchase_cost * it.quantity),
                    tax=float(it.tax_amount),
                    discount=0.0,
                    amount=float(it.purchase_cost * it.quantity),
                    total=float(it.total_amount)
                ))
            
            bills.append(ReportExportBill(
                bill_number=vbill.bill_number,
                bill_date=vbill.bill_date.strftime("%d/%m/%Y"),
                due_date=vbill.due_date.strftime("%d/%m/%Y") if vbill.due_date else None,
                party_name=vbill.vendor.name if vbill.vendor else "N/A",
                party_label="Supplier",
                gstin=vbill.supplier_gstin or (vbill.vendor.gstin if vbill.vendor and hasattr(vbill.vendor, 'gstin') else None),
                subtotal=float(vbill.taxable_amount),
                discount=0.0,
                tax_total=float(vbill.tax_amount),
                round_off=0.0,
                grand_total=float(vbill.total_amount),
                amount_paid=float(vbill.amount_paid),
                balance_due=float(vbill.balance_due),
                items=items
            ))
        return bills

    def _get_sales_return_data(self, session, company_id: str, start_date: date, end_date: date) -> List[ReportExportBill]:
        returns_db = (
            session.query(SalesReturn)
            .options(joinedload(SalesReturn.customer), joinedload(SalesReturn.invoice), joinedload(SalesReturn.items).joinedload(SalesReturnItem.product))
            .filter(SalesReturn.company_id == company_id)
            .filter(SalesReturn.return_date.between(start_date, end_date))
            .order_by(SalesReturn.return_date.asc(), SalesReturn.return_number.asc())
            .all()
        )
        
        bills = []
        for ret in returns_db:
            items = []
            for it in ret.items:
                items.append(ReportExportItem(
                    date=ret.return_date.strftime("%d/%m/%Y"),
                    bill_no=ret.return_number,
                    party_name=ret.customer.name if ret.customer else "N/A",
                    original_bill_no=ret.invoice.invoice_number if ret.invoice else "N/A",
                    product=it.product.name if it.product else "N/A",
                    qty=float(it.quantity),
                    uom=it.unit,
                    rate=float(it.rate),
                    tax_rate=float(it.tax_rate) if hasattr(it, 'tax_rate') else 0.0,
                    taxable_amount=float(it.quantity * it.rate),
                    tax=float(it.tax_amount),
                    discount=0.0,
                    amount=float(it.quantity * it.rate),
                    total=float(it.total_amount)
                ))
            
            bills.append(ReportExportBill(
                bill_number=ret.return_number,
                bill_date=ret.return_date.strftime("%d/%m/%Y"),
                due_date=None,
                party_name=ret.customer.name if ret.customer else "N/A",
                party_label="Customer",
                gstin=ret.customer.gstin if ret.customer and hasattr(ret.customer, 'gstin') else None,
                subtotal=float(ret.total_amount),
                discount=0.0,
                tax_total=0.0,
                round_off=0.0,
                grand_total=float(ret.total_amount),
                amount_paid=0.0,
                balance_due=float(ret.total_amount),
                items=items
            ))
        return bills

    def _get_vendor_return_data(self, session, company_id: str, start_date: date, end_date: date) -> List[ReportExportBill]:
        returns_db = (
            session.query(VendorReturn)
            .options(joinedload(VendorReturn.vendor), joinedload(VendorReturn.vendor_bill), joinedload(VendorReturn.items).joinedload(VendorReturnItem.product))
            .filter(VendorReturn.company_id == company_id)
            .filter(VendorReturn.return_date.between(start_date, end_date))
            .order_by(VendorReturn.return_date.asc(), VendorReturn.return_number.asc())
            .all()
        )
        
        bills = []
        for ret in returns_db:
            items = []
            for it in ret.items:
                items.append(ReportExportItem(
                    date=ret.return_date.strftime("%d/%m/%Y"),
                    bill_no=ret.return_number,
                    party_name=ret.vendor.name if ret.vendor else "N/A",
                    original_bill_no=ret.vendor_bill.bill_number if ret.vendor_bill else "N/A",
                    product=it.product.name if it.product else "N/A",
                    qty=float(it.quantity),
                    uom=it.uom,
                    rate=float(it.purchase_cost),
                    tax_rate=float(it.tax_rate),
                    taxable_amount=float(it.quantity * it.purchase_cost),
                    tax=float(it.tax_amount),
                    discount=0.0,
                    amount=float(it.quantity * it.purchase_cost),
                    total=float(it.total_amount)
                ))
            
            bills.append(ReportExportBill(
                bill_number=ret.return_number,
                bill_date=ret.return_date.strftime("%d/%m/%Y"),
                due_date=None,
                party_name=ret.vendor.name if ret.vendor else "N/A",
                party_label="Supplier",
                gstin=ret.vendor.gstin if ret.vendor and hasattr(ret.vendor, 'gstin') else None,
                subtotal=float(ret.total_amount),
                discount=0.0,
                tax_total=0.0,
                round_off=0.0,
                grand_total=float(ret.total_amount),
                amount_paid=0.0,
                balance_due=float(ret.total_amount),
                items=items
            ))
        return bills

    def generate_excel(self, data: ReportExportResponse) -> io.BytesIO:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Report"
        
        title_font = Font(size=14, bold=True)
        bold_font = Font(bold=True)
        header_fill = PatternFill(start_color="E0E0E0", end_color="E0E0E0", fill_type="solid")
        
        ws.append([data.company_name])
        ws.cell(row=1, column=1).font = title_font
        ws.append([])
        
        ws.append([data.report_type])
        ws.cell(row=3, column=1).font = bold_font
        ws.append([f"Period: {data.period_from} to {data.period_to}"])
        ws.append([])
        
        current_row = 6
        
        if data.is_product_level and data.bills:
            if data.report_type == "Sales Register":
                cols = ["Date", "Bill No", "Due Date", "GSTIN", "Customer", "Product", "Qty", "UOM", "Rate", "Tax Rate", "Taxable Amt", "Tax Amt", "Discount", "Amount", "Total"]
            elif data.report_type == "Purchase Register":
                cols = ["Date", "Bill No", "Due Date", "GSTIN", "Supplier", "Product", "Qty", "UOM", "Rate", "Tax Rate", "Taxable Amt", "Tax Amt", "Discount", "Amount", "Total"]
            elif data.report_type == "Sales Return":
                cols = ["Date", "Return No", "Original Bill No", "Customer", "Product", "Qty Returned", "UOM", "Rate", "Tax Rate", "Taxable Amt", "Tax", "Amount", "Total"]
            else: # Vendor Return
                cols = ["Date", "Return No", "Original Vendor Bill No", "Supplier", "Product", "Qty Returned", "UOM", "Rate", "Tax Rate", "Taxable Amt", "Tax", "Amount", "Total"]
                
            for bill in data.bills:
                ws.cell(row=current_row, column=1, value=f"Bill No: {bill.bill_number}")
                ws.cell(row=current_row, column=2, value=f"Date: {bill.bill_date}")
                ws.cell(row=current_row, column=3, value=f"{bill.party_label}: {bill.party_name}")
                for i in range(1, 4):
                    ws.cell(row=current_row, column=i).font = bold_font
                    ws.cell(row=current_row, column=i).fill = header_fill
                current_row += 1
                
                # Table Headers
                for col_idx, col_name in enumerate(cols, 1):
                    cell = ws.cell(row=current_row, column=col_idx, value=col_name)
                    cell.font = bold_font
                current_row += 1
                
                # Items
                for item in bill.items:
                    if data.report_type in ["Sales Register", "Purchase Register"]:
                        row_data = [
                            item.date, item.bill_no, bill.due_date, bill.gstin, item.party_name, item.product, 
                            item.qty, item.uom, item.rate, item.tax_rate, item.taxable_amount, item.tax, item.discount, item.amount, item.total
                        ]
                    else:
                        row_data = [
                            item.date, item.bill_no, item.original_bill_no, item.party_name, item.product, 
                            item.qty, item.uom, item.rate, item.tax_rate, item.taxable_amount, item.tax, item.amount, item.total
                        ]
                        
                    for col_idx, val in enumerate(row_data, 1):
                        ws.cell(row=current_row, column=col_idx, value=val)
                    current_row += 1
                
                current_row += 1
                
            if data.tax_summary:
                ws.cell(row=current_row, column=1, value="Tax Summary")
                ws.cell(row=current_row, column=1).font = bold_font
                current_row += 1
                
                tax_cols = ["Tax Rate (%)", "Taxable Amount", "Total Tax"]
                for col_idx, col_name in enumerate(tax_cols, 1):
                    cell = ws.cell(row=current_row, column=col_idx, value=col_name)
                    cell.font = bold_font
                current_row += 1
                
                for t in data.tax_summary:
                    row_data = [t.tax_rate, t.taxable_amount, t.total_tax]
                    for col_idx, val in enumerate(row_data, 1):
                        ws.cell(row=current_row, column=col_idx, value=val)
                    current_row += 1

        elif not data.is_product_level and data.summary_rows:
            # Table Headers
            for col_idx, col_name in enumerate(data.summary_headers or [], 1):
                cell = ws.cell(row=current_row, column=col_idx, value=col_name)
                cell.font = bold_font
                cell.fill = header_fill
            current_row += 1
            
            for r in data.summary_rows:
                # Dynamic mapping based on headers
                row_data = []
                if "gst_report" in data.report_type.lower():
                    row_data = [r.date, r.transaction_no, r.party_name, r.extra.get("type"), r.amount, r.tax_amount, r.extra.get("cgst"), r.extra.get("sgst"), r.extra.get("igst"), r.tax_amount]
                elif "payment" in data.report_type.lower():
                    row_data = [r.date, r.party_name, r.transaction_no, r.description, r.extra.get("method"), r.extra.get("reference"), r.amount]
                elif "stock" in data.report_type.lower():
                    row_data = [r.description, r.extra.get("sku"), r.extra.get("uom"), r.extra.get("quantity_on_hand"), r.extra.get("reorder_level"), r.extra.get("status"), r.extra.get("value")]
                
                for col_idx, val in enumerate(row_data, 1):
                    ws.cell(row=current_row, column=col_idx, value=val)
                current_row += 1
        
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output

    def generate_csv(self, data: ReportExportResponse) -> io.StringIO:
        output = io.StringIO()
        writer = csv.writer(output)
        
        writer.writerow([data.company_name])
        writer.writerow([])
        writer.writerow([data.report_type])
        writer.writerow([f"Period: {data.period_from} to {data.period_to}"])
        writer.writerow([])
        
        if data.is_product_level and data.bills:
            if data.report_type == "Sales Register":
                cols = ["Date", "Bill No", "Due Date", "GSTIN", "Customer", "Product", "Qty", "UOM", "Rate", "Tax Rate", "Taxable Amt", "Tax Amt", "Discount", "Amount", "Total"]
            elif data.report_type == "Purchase Register":
                cols = ["Date", "Bill No", "Due Date", "GSTIN", "Supplier", "Product", "Qty", "UOM", "Rate", "Tax Rate", "Taxable Amt", "Tax Amt", "Discount", "Amount", "Total"]
            elif data.report_type == "Sales Return":
                cols = ["Date", "Return No", "Original Bill No", "Customer", "Product", "Qty Returned", "UOM", "Rate", "Tax Rate", "Taxable Amt", "Tax", "Amount", "Total"]
            else: # Vendor Return
                cols = ["Date", "Return No", "Original Vendor Bill No", "Supplier", "Product", "Qty Returned", "UOM", "Rate", "Tax Rate", "Taxable Amt", "Tax", "Amount", "Total"]
                
            writer.writerow(cols)
            
            for bill in data.bills:
                for item in bill.items:
                    if data.report_type in ["Sales Register", "Purchase Register"]:
                        row_data = [
                            item.date, item.bill_no, bill.due_date, bill.gstin, item.party_name, item.product, 
                            item.qty, item.uom, item.rate, item.tax_rate, item.taxable_amount, item.tax, item.discount, item.amount, item.total
                        ]
                    else:
                        row_data = [
                            item.date, item.bill_no, item.original_bill_no, item.party_name, item.product, 
                            item.qty, item.uom, item.rate, item.tax_rate, item.taxable_amount, item.tax, item.amount, item.total
                        ]
                    writer.writerow(row_data)
                    
            if data.tax_summary:
                writer.writerow([])
                writer.writerow(["Tax Summary"])
                writer.writerow(["Tax Rate (%)", "Taxable Amount", "Total Tax"])
                for t in data.tax_summary:
                    writer.writerow([t.tax_rate, t.taxable_amount, t.total_tax])
                    
        elif not data.is_product_level and data.summary_rows:
            writer.writerow(data.summary_headers or [])
            for r in data.summary_rows:
                if "gst_report" in data.report_type.lower():
                    row_data = [r.date, r.transaction_no, r.party_name, r.extra.get("type"), r.amount, r.tax_amount, r.extra.get("cgst"), r.extra.get("sgst"), r.extra.get("igst"), r.tax_amount]
                elif "payment" in data.report_type.lower():
                    row_data = [r.date, r.party_name, r.transaction_no, r.description, r.extra.get("method"), r.extra.get("reference"), r.amount]
                elif "stock" in data.report_type.lower():
                    row_data = [r.description, r.extra.get("sku"), r.extra.get("uom"), r.extra.get("quantity_on_hand"), r.extra.get("reorder_level"), r.extra.get("status"), r.extra.get("value")]
                else:
                    row_data = []
                writer.writerow(row_data)

        output.seek(0)
        return output
