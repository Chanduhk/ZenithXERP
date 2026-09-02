"""
ZenithX ERP — Returns API Schemas

Clean, complete Pydantic schemas for SalesReturns and VendorReturns.
"""

from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from datetime import date


# ── Shared ────────────────────────────────────────────────────────────────────

class ProductBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str

class CustomerBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str

class VendorBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str

class InvoiceBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    invoice_number: str

class VendorBillBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    bill_number: str


# ── Sales Return ──────────────────────────────────────────────────────────────

class SalesReturnItemCreate(BaseModel):
    product_id: str
    quantity: float
    unit: Optional[str] = "Nos"
    rate: float
    tax_rate: float = 0.0

class SalesReturnItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    product_id: str
    quantity: float
    unit: str
    rate: float
    tax_rate: float
    tax_amount: float
    total_amount: float
    product: Optional[ProductBrief] = None

class SalesReturnCreate(BaseModel):
    customer_id: str
    invoice_id: str
    return_number: Optional[str] = None
    return_date: Optional[date] = None
    notes: Optional[str] = None
    items: List[SalesReturnItemCreate]

class SalesReturnResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    company_id: str
    customer_id: str
    invoice_id: str
    return_number: str
    return_date: date
    status: str
    notes: Optional[str] = None
    total_amount: float
    customer: Optional[CustomerBrief] = None
    invoice: Optional[InvoiceBrief] = None
    items: List[SalesReturnItemResponse] = []


# ── Vendor Return ─────────────────────────────────────────────────────────────

class VendorReturnItemCreate(BaseModel):
    product_id: str
    quantity: float
    uom: Optional[str] = "Nos"
    purchase_cost: Optional[float] = 0.0
    rate: Optional[float] = 0.0  # Allow frontend to send 'rate' or 'purchase_cost'
    tax_rate: float = 0.0

class VendorReturnItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    product_id: str
    quantity: float
    uom: str
    purchase_cost: float
    tax_rate: float
    tax_amount: float
    total_amount: float
    product: Optional[ProductBrief] = None

class VendorReturnCreate(BaseModel):
    vendor_id: str
    vendor_bill_id: str
    return_number: Optional[str] = None
    return_date: Optional[date] = None
    notes: Optional[str] = None
    items: List[VendorReturnItemCreate]

class VendorReturnResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    company_id: str
    vendor_id: str
    vendor_bill_id: str
    return_number: str
    return_date: date
    status: str
    notes: Optional[str] = None
    total_amount: float
    vendor: Optional[VendorBrief] = None
    vendor_bill: Optional[VendorBillBrief] = None
    items: List[VendorReturnItemResponse] = []
