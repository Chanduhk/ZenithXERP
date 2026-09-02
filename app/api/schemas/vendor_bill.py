from datetime import datetime, date
from typing import List, Optional
from pydantic import BaseModel, Field

# -----------------------------------------------------------------------------
# Vendor Bill Items
# -----------------------------------------------------------------------------
class VendorBillItemBase(BaseModel):
    product_id: str
    description: Optional[str] = None
    quantity: float = Field(..., gt=0)
    uom: str = "Nos"
    purchase_cost: float = Field(0.0, ge=0)
    tax_rate: float = Field(0.0, ge=0, le=100)

class VendorBillItemCreate(VendorBillItemBase):
    pass

class VendorBillItemResponse(VendorBillItemBase):
    id: str
    product_name: Optional[str] = None
    tax_amount: float
    total_amount: float

    model_config = {"from_attributes": True}

# -----------------------------------------------------------------------------
# Vendor Bills
# -----------------------------------------------------------------------------
class VendorBillBase(BaseModel):
    vendor_id: str
    bill_number: str
    bill_date: date
    due_date: Optional[date] = None
    reference_number: Optional[str] = None
    supplier_gstin: Optional[str] = None
    attachment_path: Optional[str] = None
    notes: Optional[str] = None
    credit_amount: float = Field(0.0, ge=0)
    debit_amount: float = Field(0.0, ge=0)
    payment_status: str = "unpaid"

class VendorBillCreate(VendorBillBase):
    items: List[VendorBillItemCreate]

class VendorBillUpdate(BaseModel):
    vendor_id: Optional[str] = None
    bill_number: Optional[str] = None
    bill_date: Optional[date] = None
    due_date: Optional[date] = None
    reference_number: Optional[str] = None
    supplier_gstin: Optional[str] = None
    attachment_path: Optional[str] = None
    notes: Optional[str] = None
    credit_amount: Optional[float] = None
    debit_amount: Optional[float] = None
    payment_status: Optional[str] = None
    items: Optional[List[VendorBillItemCreate]] = None

class VendorBillResponse(VendorBillBase):
    id: str
    company_id: str
    vendor_name: Optional[str] = None
    status: str
    taxable_amount: float
    tax_amount: float
    total_amount: float
    amount_paid: float
    balance_due: float
    items: List[VendorBillItemResponse]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

# -----------------------------------------------------------------------------
# Vendor Payments
# -----------------------------------------------------------------------------
class VendorPaymentBase(BaseModel):
    payment_date: date
    amount: float = Field(..., gt=0)
    payment_method: str = "bank_transfer"
    reference_number: Optional[str] = None
    notes: Optional[str] = None

class VendorPaymentCreate(VendorPaymentBase):
    pass

class VendorPaymentResponse(VendorPaymentBase):
    id: str
    vendor_id: str
    vendor_bill_id: str
    created_at: datetime

    model_config = {"from_attributes": True}
