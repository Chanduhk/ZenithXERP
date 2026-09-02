"""
ZenithX ERP — MRP (Material Requirements Planning) Service
"""

import uuid
from typing import List
from app.repositories.inventory_repository import InventoryRepository
from app.models.inventory import PurchaseOrder, PurchaseOrderItem, POStatus
from app.core.exceptions import ValidationError

class MRPService:
    """Engine for generating procurement requests and checking stock availability."""
    
    def __init__(self, inventory_repo: InventoryRepository):
        self._repo = inventory_repo
        
    def generate_purchase_order(self, company_id: str, vendor_id: str, items_data: List[dict]) -> PurchaseOrder:
        """
        Creates a new Purchase Order based on MRP analysis.
        items_data format: [{"product_id": "...", "quantity": 10.0, "unit_price": 50.0}]
        """
        if not items_data:
            raise ValidationError("Purchase Order must contain at least one item")
            
        po = PurchaseOrder(
            company_id=company_id,
            vendor_id=vendor_id,
            po_number=f"PO-{uuid.uuid4().hex[:8].upper()}",
            status=POStatus.DRAFT,
            total_amount=0.0
        )
        
        total = 0.0
        for item_data in items_data:
            if item_data.get("quantity", 0) <= 0:
                raise ValidationError("Item quantity must be positive")
                
            line_total = item_data["quantity"] * item_data["unit_price"]
            total += line_total
            
            po_item = PurchaseOrderItem(
                company_id=company_id,
                product_id=item_data["product_id"],
                quantity_ordered=item_data["quantity"],
                unit_price=item_data["unit_price"],
                total_price=line_total
            )
            po.items.append(po_item)
            
        po.total_amount = total
        return self._repo.create_purchase_order(po)
