from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime

class VendorBase(BaseModel):
    name: str
    display_name: Optional[str] = None
    vendor_code: Optional[str] = None
    contact_person: Optional[str] = None
    alternate_mobile: Optional[str] = None
    vendor_type: str = "supplier"
    gstin: Optional[str] = None
    pan: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    website: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: str = "India"
    pincode: Optional[str] = None
    payment_terms: Optional[str] = "Net 30"
    opening_balance: float = 0.0
    notes: Optional[str] = None

class VendorCreate(VendorBase):
    pass

class VendorUpdate(VendorBase):
    name: Optional[str] = None

class VendorResponse(VendorBase):
    id: str
    company_id: str
    is_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
