from pydantic import BaseModel, ConfigDict
from typing import Optional

class CompanyResponse(BaseModel):
    id: str
    name: str
    legal_name: Optional[str] = None
    business_type: Optional[str] = None
    industry: Optional[str] = None
    business_description: Optional[str] = None
    year_established: Optional[int] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    pincode: Optional[str] = None
    phone: Optional[str] = None
    alternate_phone: Optional[str] = None
    email: Optional[str] = None
    alternate_email: Optional[str] = None
    website: Optional[str] = None
    alternate_website: Optional[str] = None
    gstin: Optional[str] = None
    pan: Optional[str] = None
    cin: Optional[str] = None
    bank_name: Optional[str] = None
    bank_branch: Optional[str] = None
    account_number: Optional[str] = None
    ifsc_code: Optional[str] = None
    upi_id: Optional[str] = None
    currency: Optional[str] = None
    currency_symbol: Optional[str] = None
    financial_year_start: Optional[str] = None
    invoice_prefix: Optional[str] = None
    quotation_prefix: Optional[str] = None
    brand_name: Optional[str] = None
    tagline: Optional[str] = None
    authorized_signatory: Optional[str] = None
    invoice_terms_and_conditions: Optional[str] = None
    quotation_terms_and_conditions: Optional[str] = None
    thank_you_message: Optional[str] = None
    logo_path: Optional[str] = None
    logo_url: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)

class CompanyCreate(BaseModel):
    name: str
    legal_name: Optional[str] = None
    business_type: Optional[str] = None
    industry: Optional[str] = None
    business_description: Optional[str] = None
    year_established: Optional[int] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    pincode: Optional[str] = None
    phone: Optional[str] = None
    alternate_phone: Optional[str] = None
    email: Optional[str] = None
    alternate_email: Optional[str] = None
    website: Optional[str] = None
    alternate_website: Optional[str] = None
    gstin: Optional[str] = None
    pan: Optional[str] = None
    cin: Optional[str] = None
    bank_name: Optional[str] = None
    bank_branch: Optional[str] = None
    account_number: Optional[str] = None
    ifsc_code: Optional[str] = None
    upi_id: Optional[str] = None
    currency: Optional[str] = "INR"
    currency_symbol: Optional[str] = "₹"
    financial_year_start: Optional[str] = "April"
    invoice_prefix: Optional[str] = "INV"
    quotation_prefix: Optional[str] = "QTN"
    brand_name: Optional[str] = None
    tagline: Optional[str] = None
    authorized_signatory: Optional[str] = None
    invoice_terms_and_conditions: Optional[str] = None
    quotation_terms_and_conditions: Optional[str] = None
    thank_you_message: Optional[str] = None

class CompanyUpdate(BaseModel):
    name: Optional[str] = None
    legal_name: Optional[str] = None
    business_type: Optional[str] = None
    industry: Optional[str] = None
    business_description: Optional[str] = None
    year_established: Optional[int] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    pincode: Optional[str] = None
    phone: Optional[str] = None
    alternate_phone: Optional[str] = None
    email: Optional[str] = None
    alternate_email: Optional[str] = None
    website: Optional[str] = None
    alternate_website: Optional[str] = None
    gstin: Optional[str] = None
    pan: Optional[str] = None
    cin: Optional[str] = None
    bank_name: Optional[str] = None
    bank_branch: Optional[str] = None
    account_number: Optional[str] = None
    ifsc_code: Optional[str] = None
    upi_id: Optional[str] = None
    currency: Optional[str] = None
    currency_symbol: Optional[str] = None
    financial_year_start: Optional[str] = None
    invoice_prefix: Optional[str] = None
    quotation_prefix: Optional[str] = None
    brand_name: Optional[str] = None
    tagline: Optional[str] = None
    authorized_signatory: Optional[str] = None
    invoice_terms_and_conditions: Optional[str] = None
    quotation_terms_and_conditions: Optional[str] = None
    thank_you_message: Optional[str] = None
