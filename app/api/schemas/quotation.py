from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import date

from app.models.quotation import DocumentType, QuotationStatus
from app.models.quotation_line_item import LineItemType

class QuotationLineItemResponse(BaseModel):
    id: str
    product_id: Optional[str] = None
    service_id: Optional[str] = None
    item_type: LineItemType
    description: str
    quantity: float
    unit: str
    unit_cost: float
    markup_percentage: float
    unit_price: float
    tax_rate: float
    total: float
    sort_order: int

    model_config = ConfigDict(from_attributes=True)

class QuotationRoomResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    sort_order: int
    line_items: List[QuotationLineItemResponse] = []

    model_config = ConfigDict(from_attributes=True)

class CustomerBrief(BaseModel):
    id: str
    name: str
    customer_code: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)

class QuotationBase(BaseModel):
    id: str
    document_number: str
    document_type: DocumentType
    status: QuotationStatus
    document_date: date
    valid_until: Optional[date] = None
    customer_id: str
    project_id: Optional[str] = None
    
    subtotal: float
    tax_total: float
    discount: float
    grand_total: float
    
    terms_and_conditions: Optional[str] = None
    notes: Optional[str] = None

class QuotationListResponse(QuotationBase):
    customer: Optional[CustomerBrief] = None
    
    model_config = ConfigDict(from_attributes=True)

class QuotationDetailResponse(QuotationBase):
    customer: Optional[CustomerBrief] = None
    rooms: List[QuotationRoomResponse] = []
    
    cgst_total: float = 0.0
    sgst_total: float = 0.0
    igst_total: float = 0.0
    taxable_amount: float = 0.0
    round_off: float = 0.0

    model_config = ConfigDict(from_attributes=True)

class QuotationItemCreate(BaseModel):
    product_id: Optional[str] = None
    service_id: Optional[str] = None
    description: str = Field(..., min_length=1, max_length=500)
    quantity: float = Field(..., gt=0)
    unit: str = Field("Nos", max_length=20)
    unit_price: float = Field(default=0.0, ge=0)
    unit_cost: float = Field(default=0.0, ge=0)
    markup_percentage: float = Field(default=0.0, ge=0)
    tax_rate: float = Field(default=18.0, ge=0)

class QuotationCreate(BaseModel):
    customer_id: str
    document_number: Optional[str] = None
    document_type: DocumentType = DocumentType.QUOTATION
    document_date: Optional[date] = None
    valid_until: Optional[date] = None
    
    project_id: Optional[str] = None
    
    terms_and_conditions: Optional[str] = None
    notes: Optional[str] = None
    
    items: List[QuotationItemCreate] = Field(default_factory=list)

class QuotationUpdate(BaseModel):
    customer_id: Optional[str] = None
    document_number: Optional[str] = None
    document_type: Optional[DocumentType] = None
    document_date: Optional[date] = None
    valid_until: Optional[date] = None
    status: Optional[QuotationStatus] = None
    
    project_id: Optional[str] = None
    
    terms_and_conditions: Optional[str] = None
    notes: Optional[str] = None
    
    items: Optional[List[QuotationItemCreate]] = None
