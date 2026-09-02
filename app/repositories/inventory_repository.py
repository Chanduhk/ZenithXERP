"""
ZenithX ERP — Inventory Repository
"""

from typing import List, Optional
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select

from app.models.inventory import Warehouse, InventoryItem, StockTransaction, PurchaseOrder, VendorBill, VendorBillItem, VendorReturn, VendorReturnItem
from app.models.product import Product
from app.core.exceptions import EntityNotFoundError

class InventoryRepository:
    """Consolidated repository for inventory entities."""
    
    def __init__(self, session: Session):
        self._session = session
        
    def get_default_warehouse(self, company_id: str) -> Optional[Warehouse]:
        return self._session.execute(
            select(Warehouse).where(
                Warehouse.company_id == company_id,
                Warehouse.is_default == True,
                Warehouse.is_deleted == False
            )
        ).scalar_one_or_none()

    def create_warehouse(self, warehouse: Warehouse) -> Warehouse:
        self._session.add(warehouse)
        self._session.commit()
        self._session.refresh(warehouse)
        return warehouse
        
    def get_inventory_item(self, company_id: str, warehouse_id: str, product_id: str) -> Optional[InventoryItem]:
        return self._session.execute(
            select(InventoryItem).where(
                InventoryItem.company_id == company_id,
                InventoryItem.warehouse_id == warehouse_id,
                InventoryItem.product_id == product_id,
                InventoryItem.is_deleted == False
            )
        ).scalar_one_or_none()
        
    def create_inventory_item(self, item: InventoryItem) -> InventoryItem:
        self._session.add(item)
        self._session.commit()
        self._session.refresh(item)
        return item
        
    def record_transaction(self, transaction: StockTransaction) -> StockTransaction:
        self._session.add(transaction)
        self._session.commit()
        self._session.refresh(transaction)
        return transaction

    def record_transaction_no_commit(self, transaction: StockTransaction) -> StockTransaction:
        self._session.add(transaction)
        self._session.flush()
        return transaction

    def adjust_product_stock(self, product_id: str, delta: float) -> Product:
        product = self._session.get(Product, product_id)
        if not product:
            raise EntityNotFoundError("Product", product_id)
        product.current_stock = float(product.current_stock or 0) + float(delta or 0)
        product.bump_version()
        return product

    def get_vendor_bill(self, bill_id: str) -> Optional[VendorBill]:
        return self._session.execute(
            select(VendorBill)
            .options(selectinload(VendorBill.items).selectinload(VendorBillItem.product))
            .options(selectinload(VendorBill.vendor))
            .where(VendorBill.id == bill_id, VendorBill.is_deleted == False)
        ).scalar_one_or_none()

    def get_vendor_bill_with_vendor(self, bill_id: str) -> Optional[VendorBill]:
        """Eagerly load vendor and items with products for PDF / preview."""
        return self._session.execute(
            select(VendorBill)
            .options(selectinload(VendorBill.items).selectinload(VendorBillItem.product))
            .options(selectinload(VendorBill.vendor))
            .where(VendorBill.id == bill_id, VendorBill.is_deleted == False)
        ).scalar_one_or_none()

    def get_vendor_bills(self, company_id: str, vendor_id: str | None = None) -> List[VendorBill]:
        stmt = (
            select(VendorBill)
            .options(selectinload(VendorBill.items))
            .options(selectinload(VendorBill.vendor))
            .where(VendorBill.company_id == company_id, VendorBill.is_deleted == False)
            .order_by(VendorBill.bill_date.desc())
        )
        if vendor_id:
            stmt = stmt.where(VendorBill.vendor_id == vendor_id)
        return list(self._session.execute(stmt).unique().scalars().all())

    def search_vendor_bills(self, company_id: str, search_term: str = "") -> List[VendorBill]:
        """Search vendor bills by bill number, vendor name, or reference."""
        from app.models.vendor import Vendor
        stmt = (
            select(VendorBill)
            .join(Vendor, VendorBill.vendor_id == Vendor.id)
            .options(selectinload(VendorBill.items))
            .options(selectinload(VendorBill.vendor))
            .where(VendorBill.company_id == company_id, VendorBill.is_deleted == False)
            .order_by(VendorBill.bill_date.desc())
        )
        if search_term:
            pattern = f"%{search_term}%"
            stmt = stmt.where(
                VendorBill.bill_number.ilike(pattern)
                | Vendor.name.ilike(pattern)
                | VendorBill.reference_number.ilike(pattern)
            )
        return list(self._session.execute(stmt).unique().scalars().all())

    def save_vendor_bill(self, bill: VendorBill) -> VendorBill:
        self._session.add(bill)
        self._session.commit()
        self._session.refresh(bill)
        return bill

    def flush_vendor_bill(self, bill: VendorBill) -> VendorBill:
        self._session.add(bill)
        self._session.flush()
        return bill

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    def get_vendor_return(self, return_id: str) -> Optional[VendorReturn]:
        from app.models.inventory import VendorReturn, VendorReturnItem
        return self._session.execute(
            select(VendorReturn)
            .options(selectinload(VendorReturn.items).selectinload(VendorReturnItem.product))
            .options(selectinload(VendorReturn.vendor))
            .where(VendorReturn.id == return_id, VendorReturn.is_deleted == False)
        ).scalar_one_or_none()

    def get_vendor_returns(self, company_id: str) -> List[VendorReturn]:
        from app.models.inventory import VendorReturn, VendorReturnItem
        return list(self._session.execute(
            select(VendorReturn)
            .options(selectinload(VendorReturn.items).selectinload(VendorReturnItem.product))
            .options(selectinload(VendorReturn.vendor))
            .where(VendorReturn.company_id == company_id, VendorReturn.is_deleted == False)
            .order_by(VendorReturn.return_date.desc())
        ).unique().scalars().all())

    def flush_vendor_return(self, vendor_return: VendorReturn) -> VendorReturn:
        self._session.add(vendor_return)
        self._session.flush()
        return vendor_return

        
    def get_purchase_orders(self, company_id: str) -> List[PurchaseOrder]:
        return list(self._session.execute(
            select(PurchaseOrder).where(
                PurchaseOrder.company_id == company_id,
                PurchaseOrder.is_deleted == False
            )
        ).scalars().all())
        
    def create_purchase_order(self, po: PurchaseOrder) -> PurchaseOrder:
        self._session.add(po)
        self._session.commit()
        self._session.refresh(po)
        return po
