"""
ZenithX ERP — Inventory & MRP Models
"""

from typing import Optional, List
from datetime import datetime, date
from sqlalchemy import String, Float, ForeignKey, DateTime, Date, Enum as SQLEnum, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.database.base_entity import BaseEntity

class TransactionType(enum.Enum):
    IN = "in"
    OUT = "out"
    TRANSFER = "transfer"
    ADJUSTMENT = "adjustment"

class POStatus(enum.Enum):
    DRAFT = "draft"
    ISSUED = "issued"
    PARTIAL = "partial"
    RECEIVED = "received"
    CANCELLED = "cancelled"

class Warehouse(BaseEntity):
    """Physical or virtual storage location."""
    __tablename__ = "warehouses"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    location: Mapped[Optional[str]] = mapped_column(String(200))
    is_default: Mapped[bool] = mapped_column(default=False, nullable=False)

class InventoryItem(BaseEntity):
    """Tracks stock levels of a specific product in a specific warehouse."""
    __tablename__ = "inventory_items"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    warehouse_id: Mapped[str] = mapped_column(String(36), ForeignKey("warehouses.id"), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False, index=True)
    
    quantity_on_hand: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    quantity_reserved: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    reorder_level: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    
    warehouse = relationship("Warehouse")
    product = relationship("Product")

class StockTransaction(BaseEntity):
    """Immutable ledger of all stock movements."""
    __tablename__ = "stock_transactions"
    
    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    inventory_item_id: Mapped[str] = mapped_column(String(36), ForeignKey("inventory_items.id"), nullable=False)
    
    transaction_type: Mapped[TransactionType] = mapped_column(SQLEnum(TransactionType), nullable=False)
    quantity: Mapped[float] = mapped_column(Float, nullable=False) # Positive for IN, Negative for OUT
    transaction_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    
    reference_id: Mapped[Optional[str]] = mapped_column(String(100)) # e.g., PO ID, Project ID
    notes: Mapped[Optional[str]] = mapped_column(Text)
    
    inventory_item = relationship("InventoryItem")

class PurchaseOrder(BaseEntity):
    """Procurement document for ordering materials from vendors."""
    __tablename__ = "purchase_orders"
    
    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    po_number: Mapped[str] = mapped_column(String(50), nullable=False, index=True, unique=True)
    vendor_id: Mapped[str] = mapped_column(String(36), ForeignKey("vendors.id"), nullable=False, index=True)
    project_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("projects.id"), index=True)
    
    status: Mapped[POStatus] = mapped_column(SQLEnum(POStatus), default=POStatus.DRAFT, nullable=False)
    issue_date: Mapped[Optional[date]] = mapped_column(Date)
    expected_delivery: Mapped[Optional[date]] = mapped_column(Date)
    
    total_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    
    vendor = relationship("Vendor")
    items: Mapped[List["PurchaseOrderItem"]] = relationship("PurchaseOrderItem", back_populates="purchase_order", cascade="all, delete-orphan")

class PurchaseOrderItem(BaseEntity):
    """Line item for a Purchase Order."""
    __tablename__ = "purchase_order_items"
    
    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    purchase_order_id: Mapped[str] = mapped_column(String(36), ForeignKey("purchase_orders.id"), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    
    quantity_ordered: Mapped[float] = mapped_column(Float, nullable=False)
    quantity_received: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    total_price: Mapped[float] = mapped_column(Float, nullable=False)
    
    purchase_order = relationship("PurchaseOrder", back_populates="items")
    product = relationship("Product")


class VendorPayment(BaseEntity):
    """Payment made to a vendor against purchase payables."""

    __tablename__ = "vendor_payments"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    vendor_id: Mapped[str] = mapped_column(String(36), ForeignKey("vendors.id"), nullable=False, index=True)
    purchase_order_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("purchase_orders.id"), index=True)
    vendor_bill_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("vendor_bills.id"), index=True)

    payment_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    payment_method: Mapped[str] = mapped_column(String(50), default="bank_transfer", nullable=False)
    reference_number: Mapped[Optional[str]] = mapped_column(String(100))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    vendor = relationship("Vendor")
    purchase_order = relationship("PurchaseOrder")
    vendor_bill = relationship("VendorBill", back_populates="payments")


class VendorBill(BaseEntity):
    """Supplier GST bill that receives stock into inventory."""

    __tablename__ = "vendor_bills"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    vendor_id: Mapped[str] = mapped_column(String(36), ForeignKey("vendors.id"), nullable=False, index=True)
    bill_number: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    bill_date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[Optional[date]] = mapped_column(Date)
    reference_number: Mapped[Optional[str]] = mapped_column(String(100))
    supplier_gstin: Mapped[Optional[str]] = mapped_column(String(20))
    attachment_path: Mapped[Optional[str]] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(20), default="active", server_default="'active'", nullable=False)
    taxable_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tax_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    credit_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    debit_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    amount_paid: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    balance_due: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    payment_status: Mapped[str] = mapped_column(String(20), default="unpaid", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    vendor = relationship("Vendor")
    
    @property
    def vendor_name(self) -> str | None:
        return self.vendor.name if self.vendor else None
        
    items: Mapped[List["VendorBillItem"]] = relationship("VendorBillItem", back_populates="vendor_bill", cascade="all, delete-orphan")
    payments: Mapped[List["VendorPayment"]] = relationship("VendorPayment", back_populates="vendor_bill", cascade="all, delete-orphan")


class VendorBillItem(BaseEntity):
    """Line item on a supplier bill."""

    __tablename__ = "vendor_bill_items"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    vendor_bill_id: Mapped[str] = mapped_column(String(36), ForeignKey("vendor_bills.id"), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(String(255))
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    uom: Mapped[str] = mapped_column(String(50), default="Nos", nullable=False)
    purchase_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tax_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tax_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    vendor_bill = relationship("VendorBill", back_populates="items")
    product = relationship("Product")

    @property
    def product_name(self) -> Optional[str]:
        return self.product.name if self.product else None

class VendorReturn(BaseEntity):
    """Supplier return against a VendorBill."""
    __tablename__ = "vendor_returns"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    vendor_id: Mapped[str] = mapped_column(String(36), ForeignKey("vendors.id"), nullable=False, index=True)
    vendor_bill_id: Mapped[str] = mapped_column(String(36), ForeignKey("vendor_bills.id"), nullable=False, index=True)
    return_number: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    return_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="posted", server_default="'posted'", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    total_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    vendor = relationship("Vendor")
    vendor_bill = relationship("VendorBill")
    items: Mapped[List["VendorReturnItem"]] = relationship("VendorReturnItem", back_populates="vendor_return", cascade="all, delete-orphan")


class VendorReturnItem(BaseEntity):
    """Line item on a supplier return."""
    __tablename__ = "vendor_return_items"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    vendor_return_id: Mapped[str] = mapped_column(String(36), ForeignKey("vendor_returns.id"), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False, index=True)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    uom: Mapped[str] = mapped_column(String(50), default="Nos", nullable=False)
    purchase_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tax_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tax_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    vendor_return = relationship("VendorReturn", back_populates="items")
    product = relationship("Product")
