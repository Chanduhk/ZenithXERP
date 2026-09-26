from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime

class ServiceBase(BaseModel):
    name: str
    sac_code: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    unit_of_measure: str = "Hours"
    cost_price: float = 0.0
    selling_price: float = 0.0
    tax_rate: float = 18.0
    tax_type: str = "exclusive"

class ServiceCreate(ServiceBase):
    pass

class ServiceUpdate(ServiceBase):
    name: Optional[str] = None

class ServiceResponse(ServiceBase):
    id: str
    company_id: str
    is_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
