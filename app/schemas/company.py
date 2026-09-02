"""
ZenithX ERP — Company Schemas
"""

from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator

class CompanyCreateRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    @model_validator(mode="before")
    @classmethod
    def empty_strings_to_none(cls, data: dict) -> dict:
        """Convert empty strings to None for optional fields to prevent unique constraint errors."""
        for k, v in data.items():
            if isinstance(v, str) and v.strip() == "":
                data[k] = None
        return data
        
    # Basic
    name: str = Field(..., min_length=2, max_length=255)
    legal_name: Optional[str] = Field(None, max_length=255)
    business_type: str = Field(default="Proprietorship")
    business_template: str = Field(default="Interior & Exterior Contractor")
    industry: Optional[str] = Field(None, max_length=100)
    business_description: Optional[str] = None
    year_established: Optional[int] = None
    gstin: Optional[str] = Field(None, max_length=15)
    pan: Optional[str] = Field(None, max_length=10)
    cin: Optional[str] = Field(None, max_length=21)
    
    # Contact
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: str = "India"
    pincode: Optional[str] = None
    phone: Optional[str] = None
    alternate_phone: Optional[str] = None
    email: Optional[str] = None
    alternate_email: Optional[str] = None
    website: Optional[str] = None
    alternate_website: Optional[str] = None
    
    # Bank
    bank_name: Optional[str] = None
    bank_branch: Optional[str] = None
    account_number: Optional[str] = None
    ifsc_code: Optional[str] = None
    upi_id: Optional[str] = None
    
    # Financial
    financial_year_start: str = "04"
    active_financial_year: Optional[str] = None
    currency: str = "INR"
    currency_symbol: str = "₹"
    invoice_prefix: str = "INV"
    quotation_prefix: str = "QTN"
    purchase_order_prefix: str = "PO"
    tax_settings: Optional[str] = None
    
    # Branding
    logo_path: Optional[str] = None
    stamp_path: Optional[str] = None
    signature_path: Optional[str] = None
    theme: str = "auto"
    accent_color: str = "#2563EB"
    brand_name: Optional[str] = None
    authorized_signatory: Optional[str] = None
    
    # Preferences
    date_format: str = "DD/MM/YYYY"
    time_format: str = "12-hour"
    language: str = "English"
    auto_backup: bool = False
    
    # Review
    review: Optional[str] = None

class CompanyUpdateRequest(CompanyCreateRequest):
    """Company profile update payload."""
