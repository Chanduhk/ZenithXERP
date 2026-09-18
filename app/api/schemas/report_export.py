from pydantic import BaseModel, ConfigDict
from typing import List, Optional, Union, Dict, Any

class ReportExportItem(BaseModel):
    date: str
    bill_no: str
    party_name: str
    product: Optional[str] = None
    qty: Optional[float] = None
    uom: Optional[str] = None
    rate: Optional[float] = None
    tax_rate: Optional[float] = None
    taxable_amount: Optional[float] = None
    tax: Optional[float] = None
    discount: Optional[float] = None
    amount: float
    total: float
    original_bill_no: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)

class ReportExportBill(BaseModel):
    bill_number: str
    bill_date: str
    due_date: Optional[str] = None
    party_name: str
    party_label: str  # "Billed To" or "Billed From"
    gstin: Optional[str] = None
    subtotal: float = 0.0
    discount: float = 0.0
    tax_total: float = 0.0
    round_off: float = 0.0
    grand_total: float = 0.0
    amount_paid: float = 0.0
    balance_due: float = 0.0
    items: List[ReportExportItem]
    
    model_config = ConfigDict(from_attributes=True)

class ReportExportSummaryRow(BaseModel):
    date: Optional[str] = None
    transaction_no: Optional[str] = None
    party_name: Optional[str] = None
    description: Optional[str] = None
    amount: Optional[float] = None
    balance: Optional[float] = None
    tax_amount: Optional[float] = None
    extra: Optional[Dict[str, Any]] = None
    
    model_config = ConfigDict(from_attributes=True)

class TaxSummaryRow(BaseModel):
    tax_rate: float
    taxable_amount: float
    cgst: Optional[float] = None
    sgst: Optional[float] = None
    igst: Optional[float] = None
    cess: Optional[float] = None
    total_tax: float
    
    model_config = ConfigDict(from_attributes=True)

class ReportExportResponse(BaseModel):
    company_name: str
    report_type: str
    period_from: str
    period_to: str
    is_product_level: bool
    
    bills: Optional[List[ReportExportBill]] = None
    summary_rows: Optional[List[ReportExportSummaryRow]] = None
    summary_headers: Optional[List[str]] = None
    tax_summary: Optional[List[TaxSummaryRow]] = None
    
    model_config = ConfigDict(from_attributes=True)
