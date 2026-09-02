from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from typing import Annotated, Any, Dict, List
import os
from datetime import date
import io

from app.api.dependencies import get_company_context, get_container
from app.core.di_container import DIContainer
from app.services.report_service import ReportService
from app.services.pdf_service import PDFService
from app.api.schemas.company import CompanyResponse
from pydantic import BaseModel

class TaxSummarySales(BaseModel):
    taxable: float
    tax: float
    cgst: float
    sgst: float
    igst: float
    total: float

class TaxSummaryPurchases(BaseModel):
    taxable: float
    tax: float
    total: float

class TaxSummaryOverall(BaseModel):
    total_taxable: float
    total_tax: float
    net_tax_liability: float

class TaxSummaryResponse(BaseModel):
    sales: TaxSummarySales
    purchases: TaxSummaryPurchases
    overall: TaxSummaryOverall

router = APIRouter(tags=["Reports"])

@router.get("/sales")
def get_sales_register(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    start_date: date,
    end_date: date,
) -> List[Dict[str, Any]]:
    report_service = container.resolve(ReportService)
    return report_service.get_sales_register(company_id, start_date, end_date)

@router.get("/purchases")
def get_purchase_register(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    start_date: date,
    end_date: date,
) -> List[Dict[str, Any]]:
    report_service = container.resolve(ReportService)
    return report_service.get_purchase_register(company_id, start_date, end_date)

@router.get("/returns")
def get_return_report(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    start_date: date,
    end_date: date,
) -> List[Dict[str, Any]]:
    report_service = container.resolve(ReportService)
    return report_service.get_return_report(company_id, start_date, end_date)

@router.get("/stock")
def get_stock_report(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
) -> List[Dict[str, Any]]:
    report_service = container.resolve(ReportService)
    return report_service.get_stock_report(company_id)

@router.get("/payments")
def get_payment_summary(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    start_date: date,
    end_date: date,
) -> List[Dict[str, Any]]:
    report_service = container.resolve(ReportService)
    return report_service.get_payment_summary(company_id, start_date, end_date)

@router.get("/gst")
def get_gst_report(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    start_date: date,
    end_date: date,
) -> List[Dict[str, Any]]:
    report_service = container.resolve(ReportService)
    return report_service.get_gst_report(company_id, start_date, end_date)

@router.get("/tax-summary", response_model=TaxSummaryResponse)
def get_tax_summary(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    start_date: date,
    end_date: date,
):
    report_service = container.resolve(ReportService)
    return report_service.get_tax_summary(company_id, start_date, end_date)

# Mapping of report types to their grid schemas (headers, keys, widths)
REPORT_SCHEMAS = {
    "sales": {
        "title": "Sales Register",
        "headers": ["Invoice No", "Date", "Customer", "GSTIN", "Taxable", "CGST", "SGST", "IGST", "Total", "Status"],
        "keys": ["invoice_number", "invoice_date", "customer_name", "gstin", "subtotal", "cgst_amount", "sgst_amount", "igst_amount", "grand_total", "status"],
        "widths": [100, 70, 120, 90, 70, 50, 50, 50, 80, 70],
    },
    "purchases": {
        "title": "Purchase Register",
        "headers": ["Bill No", "Date", "Vendor", "GSTIN", "Taxable", "GST Amt", "Total", "Status"],
        "keys": ["bill_number", "bill_date", "vendor_name", "gstin", "taxable_amount", "tax_amount", "total_amount", "status"],
        "widths": [100, 70, 160, 100, 80, 70, 90, 80],
    },
    "returns": {
        "title": "Return Report",
        "headers": ["Document No", "Date", "Party Name", "GSTIN", "Taxable", "CGST", "SGST", "IGST", "Total", "Type"],
        "keys": ["invoice_number", "invoice_date", "party_name", "gstin", "subtotal", "cgst_amount", "sgst_amount", "igst_amount", "grand_total", "type"],
        "widths": [100, 70, 120, 90, 70, 50, 50, 50, 80, 70],
    },
    "stock": {
        "title": "Stock Report",
        "headers": ["Product", "SKU", "UOM", "Stock", "Reorder", "Status", "Value"],
        "keys": ["product_name", "sku", "uom", "quantity_on_hand", "reorder_level", "status", "value"],
        "widths": [180, 100, 60, 70, 70, 90, 80],
    },
    "payments": {
        "title": "Payment Summary",
        "headers": ["Date", "Document", "Party Name", "Type", "Method", "Amount", "Reference"],
        "keys": ["date", "document_number", "party_name", "type", "method", "amount", "reference"],
        "widths": [80, 110, 160, 100, 80, 90, 120],
    },
    "gst": {
        "title": "GST Report",
        "headers": ["Date", "Document", "Party Name", "GSTIN", "Taxable", "CGST", "SGST", "IGST", "Total GST", "Type"],
        "keys": ["date", "document_number", "party_name", "gstin", "taxable_value", "cgst", "sgst", "igst", "total_gst", "type"],
        "widths": [60, 100, 140, 100, 60, 50, 50, 50, 70, 70],
    },
    "tax-summary": {
        "title": "Tax Summary",
        "headers": ["Metric", "Amount"],
        "keys": ["metric", "amount"],
        "widths": [200, 120],
    }
}

@router.get("/{report_type}/pdf", response_class=FileResponse)
def get_report_pdf(
    report_type: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    start_date: date = Query(None),
    end_date: date = Query(None),
):
    """Generate and download a PDF for a given report type."""
    if report_type not in REPORT_SCHEMAS:
        raise HTTPException(status_code=400, detail="Invalid report type")

    schema = REPORT_SCHEMAS[report_type]
    report_service = container.resolve(ReportService)
    pdf_service = container.resolve(PDFService)
    
    # We need a company object with name, address etc for the PDF header
    # Let's resolve the CompanyRepository to get it
    from app.repositories.company_repository import CompanyRepository
    company_repo = container.resolve(CompanyRepository)
    company = company_repo.get_by_id(company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    # Fetch data
    rows = []
    if report_type == "sales":
        rows = report_service.get_sales_register(company_id, start_date, end_date)
    elif report_type == "purchases":
        rows = report_service.get_purchase_register(company_id, start_date, end_date)
    elif report_type == "returns":
        rows = report_service.get_return_report(company_id, start_date, end_date)
    elif report_type == "stock":
        rows = report_service.get_stock_report(company_id)
    elif report_type == "payments":
        rows = report_service.get_payment_summary(company_id, start_date, end_date)
    elif report_type == "gst":
        rows = report_service.get_gst_report(company_id, start_date, end_date)
    elif report_type == "tax-summary":
        rows = report_service.get_tax_summary(company_id, start_date, end_date)

    pdf_path = pdf_service.generate_report_pdf(
        company=company,
        report_title=schema["title"],
        headers=schema["headers"],
        keys=schema["keys"],
        widths=schema["widths"],
        rows=rows
    )

    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"Report_{schema['title'].replace(' ', '_')}.pdf",
        background=BackgroundTask(os.remove, pdf_path)
    )
