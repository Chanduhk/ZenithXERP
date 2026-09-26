from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime

class CustomerBase(BaseModel):
    name: str
    display_name: Optional[str] = None
    customer_code: Optional[str] = None
    contact_person: Optional[str] = None
    alternate_mobile: Optional[str] = None
    customer_type: str = "business"
    gstin: Optional[str] = None
    pan: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    website: Optional[str] = None
    billing_address_line1: Optional[str] = None
    billing_address_line2: Optional[str] = None
    billing_city: Optional[str] = None
    billing_state: Optional[str] = None
    billing_country: str = "India"
    billing_pincode: Optional[str] = None
    shipping_same_as_billing: bool = True
    shipping_address_line1: Optional[str] = None
    shipping_address_line2: Optional[str] = None
    shipping_city: Optional[str] = None
    shipping_state: Optional[str] = None
    shipping_country: str = "India"
    shipping_pincode: Optional[str] = None
    credit_limit: Optional[float] = 0.0
    credit_days: int = 0
    opening_balance: float = 0.0
    payment_terms: Optional[str] = "Net 30"
    notes: Optional[str] = None

class CustomerCreate(CustomerBase):
    pass

class CustomerUpdate(CustomerBase):
    name: Optional[str] = None

class CustomerResponse(CustomerBase):
    id: str
    company_id: str
    is_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
