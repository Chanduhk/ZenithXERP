"""
Integration tests verifying Vendor Return E2E lifecycle: Bill creation -> Return -> Cancellation -> Stock verification.
"""

from __future__ import annotations
import pytest
from datetime import date

from app.services.inventory_service import InventoryService
from app.models.inventory import TransactionType
from app.repositories.inventory_repository import InventoryRepository

def test_vendor_return_lifecycle_e2e(db_session):
    company_id = "comp-e2e-return"
    
    inventory_repo = InventoryRepository(db_session.get_scoped_session())
    inventory_service = InventoryService(inventory_repo)
    
    # 1. Setup company, warehouse and product
    from app.models.company import Company
    from app.models.inventory import Warehouse, InventoryItem
    from app.models.product import Product
    from app.models.vendor import Vendor
    
    comp = Company(id=company_id, name="Test Company", email="test@test.com", phone="123456")
    db_session.get_scoped_session().add(comp)
    db_session.get_scoped_session().commit()
    
    wh = inventory_repo.create_warehouse(Warehouse(company_id=company_id, name="Main", is_default=True))
    
    product_id = "prod-ret-1"
    prod = Product(
        id=product_id, company_id=company_id,
        name="Test Return Prod",
        track_inventory=True, current_stock=100.0,
        selling_price=150.0, purchase_price=100.0,
        tax_rate=18.0
    )
    db_session.get_scoped_session().add(prod)
    
    inventory_repo.create_inventory_item(InventoryItem(
        company_id=company_id, warehouse_id=wh.id,
        product_id=product_id, quantity_on_hand=100.0
    ))
    db_session.get_scoped_session().commit()

    # 2. Setup vendor
    vendor_id = "vend-ret-1"
    vendor = Vendor(id=vendor_id, company_id=company_id, name="Ret Vendor", is_active=True)
    db_session.get_scoped_session().add(vendor)
    db_session.get_scoped_session().commit()

    # 3. Create vendor bill
    bill_data = {
        "vendor_id": vendor_id,
        "bill_number": "BILL-RET-001",
        "bill_date": date.today(),
        "due_date": date.today(),
        "items": [
            {
                "product_id": product_id,
                "quantity": 10.0,
                "purchase_cost": 100.0,
                "tax_rate": 18.0
            }
        ]
    }
    bill = inventory_service.create_vendor_bill(company_id, bill_data)
    
    # Check that stock went up by 10 (purchased) -> total 110
    inventory_repo._session.refresh(prod)
    assert prod.current_stock == 110.0

    # 4. Create Vendor Return
    return_data = {
        "vendor_id": vendor_id,
        "vendor_bill_id": bill.id,
        "return_number": "RET-001",
        "return_date": date.today(),
        "notes": "Defective items",
        "items": [
            {
                "product_id": product_id,
                "quantity": 4.0,
                "purchase_cost": 100.0,
                "tax_rate": 18.0,
                "uom": "Nos"
            }
        ]
    }

    vendor_return = inventory_service.create_vendor_return(company_id, return_data)
    
    # Check that stock went down by 4 -> total 106
    inventory_repo._session.refresh(prod)
    assert prod.current_stock == 106.0
    
    # Check transactions
    from app.models.inventory import StockTransaction
    from sqlalchemy import select
    inv_item = inventory_repo.get_inventory_item(vendor_return.company_id, wh.id, product_id)
    txns = db_session.get_scoped_session().execute(
        select(StockTransaction).where(
            StockTransaction.inventory_item_id == inv_item.id
        ).order_by(StockTransaction.created_at)
    ).scalars().all()
    assert txns[-1].transaction_type == TransactionType.OUT
    assert txns[-1].quantity == -4.0

    # 5. Cancel Vendor Return
    inventory_service.cancel_vendor_return(vendor_return.id)
    
    # Check that stock went back up by 4 -> total 110
    inventory_repo._session.refresh(prod)
    assert prod.current_stock == 110.0
    
    txns = db_session.get_scoped_session().execute(
        select(StockTransaction).where(
            StockTransaction.inventory_item_id == inv_item.id
        ).order_by(StockTransaction.created_at)
    ).scalars().all()
    assert txns[-1].transaction_type == TransactionType.IN
    assert txns[-1].quantity == 4.0
