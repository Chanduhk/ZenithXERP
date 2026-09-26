from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime

class ProductBase(BaseModel):
    name: str
    sku: Optional[str] = None
    barcode: Optional[str] = None
    brand: Optional[str] = None
    manufacturer: Optional[str] = None
    manufacturer_part_number: Optional[str] = None
    location: Optional[str] = None
    rack_shelf_number: Optional[str] = None
    image_path: Optional[str] = None
    hsn_code: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    unit_of_measure: str = "Nos"
    purchase_price: float = 0.0
    selling_price: float = 0.0
    tax_rate: float = 18.0
    tax_type: str = "exclusive"
    track_inventory: bool = True
    opening_stock: float = 0.0
    reorder_level: float = 0.0
    maximum_stock: float = 0.0

class ProductCreate(ProductBase):
    pass

class ProductUpdate(ProductBase):
    name: Optional[str] = None
    current_stock: Optional[float] = None # Current stock can be updated through service.update_product for manual overrides, though usually handled via transactions

class ProductResponse(ProductBase):
    id: str
    company_id: str
    current_stock: float
    is_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
