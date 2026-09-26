from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import date
from enum import Enum

from app.models.invoice import InvoiceType, InvoiceStatus, PaymentMethod

class InvoiceItemResponse(BaseModel):
    id: str
    product_id: Optional[str] = None
    service_id: Optional[str] = None
    description: str
    quantity: float
    unit: str
    rate: float
    discount_percent: float
    discount_amount: float
    hsn_code: Optional[str] = None
    sac_code: Optional[str] = None
    tax_rate: float
    taxable_amount: float
    cgst_amount: float
    sgst_amount: float
    igst_amount: float
    cess_amount: float
    total: float
    sort_order: int

    model_config = ConfigDict(from_attributes=True)

class PaymentResponse(BaseModel):
    id: str
    payment_date: date
    amount: float
    payment_method: PaymentMethod
    reference_number: Optional[str] = None
    remarks: Optional[str] = None
    notes: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class CustomerBrief(BaseModel):
    id: str
    name: str
    customer_code: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)

class InvoiceBase(BaseModel):
    id: str
    invoice_number: str
    invoice_type: InvoiceType
    status: InvoiceStatus
    invoice_date: date
    due_date: Optional[date] = None
    customer_id: str
    project_id: Optional[str] = None
    quotation_id: Optional[str] = None
    billing_stage_id: Optional[str] = None
    original_invoice_id: Optional[str] = None
    
    place_of_supply: Optional[str] = None
    is_inter_state: bool
    reverse_charge: bool
    
    subtotal: float
    discount_amount: float
    cgst_total: float
    sgst_total: float
    igst_total: float
    cess_total: float
    round_off: float
    grand_total: float
    amount_in_words: Optional[str] = None
    amount_paid: float
    balance_due: float
    payment_terms: str
    
    salesperson: Optional[str] = None
    terms_and_conditions: Optional[str] = None
    notes: Optional[str] = None
    reference_number: Optional[str] = None
    
    eway_bill_number: Optional[str] = None
    eway_bill_date: Optional[date] = None

class InvoiceListResponse(InvoiceBase):
    customer: Optional[CustomerBrief] = None
    
    model_config = ConfigDict(from_attributes=True)

class InvoiceDetailResponse(InvoiceBase):
    customer: Optional[CustomerBrief] = None
    items: List[InvoiceItemResponse] = []
    payments: List[PaymentResponse] = []

    model_config = ConfigDict(from_attributes=True)

class InvoiceItemCreate(BaseModel):
    product_id: Optional[str] = None
    service_id: Optional[str] = None
    description: str = Field(..., min_length=1, max_length=500)
    quantity: float = Field(..., gt=0)
    unit: str = Field("NOS", max_length=20)
    rate: float = Field(..., ge=0)
    tax_rate: float = Field(default=18.0, ge=0)
    hsn_code: Optional[str] = None
    sac_code: Optional[str] = None

class InvoiceCreate(BaseModel):
    customer_id: str
    invoice_number: Optional[str] = None
    invoice_type: InvoiceType = InvoiceType.TAX_INVOICE
    invoice_date: Optional[date] = None
    due_date: Optional[date] = None
    payment_terms: str = "Net 30"
    
    project_id: Optional[str] = None
    quotation_id: Optional[str] = None
    billing_stage_id: Optional[str] = None
    original_invoice_id: Optional[str] = None
    
    place_of_supply: Optional[str] = None
    reverse_charge: bool = False
    
    salesperson: Optional[str] = None
    terms_and_conditions: Optional[str] = None
    notes: Optional[str] = None
    reference_number: Optional[str] = None
    
    eway_bill_number: Optional[str] = None
    eway_bill_date: Optional[date] = None
    
    items: List[InvoiceItemCreate] = Field(..., min_length=1)
    
    amount_paid: Optional[float] = None
    payment_method: Optional[PaymentMethod] = None
    payment_date: Optional[date] = None
    payment_reference_number: Optional[str] = None
    payment_remarks: Optional[str] = None

class InvoiceUpdate(BaseModel):
    customer_id: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_type: Optional[InvoiceType] = None
    invoice_date: Optional[date] = None
    due_date: Optional[date] = None
    payment_terms: Optional[str] = None
    
    project_id: Optional[str] = None
    quotation_id: Optional[str] = None
    billing_stage_id: Optional[str] = None
    original_invoice_id: Optional[str] = None
    
    place_of_supply: Optional[str] = None
    reverse_charge: Optional[bool] = None
    
    salesperson: Optional[str] = None
    terms_and_conditions: Optional[str] = None
    notes: Optional[str] = None
    reference_number: Optional[str] = None
    
    eway_bill_number: Optional[str] = None
    eway_bill_date: Optional[date] = None
    
    items: Optional[List[InvoiceItemCreate]] = None
    
    amount_paid: Optional[float] = None
    payment_method: Optional[PaymentMethod] = None
    payment_date: Optional[date] = None
    payment_reference_number: Optional[str] = None
    payment_remarks: Optional[str] = None

class PaymentCreate(BaseModel):
    amount: float = Field(..., gt=0)
    payment_date: date
    payment_method: PaymentMethod = PaymentMethod.BANK_TRANSFER
    reference_number: Optional[str] = None
    remarks: Optional[str] = None
    notes: Optional[str] = None
