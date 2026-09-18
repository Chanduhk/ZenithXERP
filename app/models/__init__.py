"""
ZenithX ERP — ORM Models Package

Re-exports all ORM model classes for convenient access.

Usage:
    from app.models import User, Company, Role
"""

from app.models.api_user import ApiUser, ApiUserCompanyAccess
from app.models.audit_log import AuditLog
from app.models.company import Company, UserCompany
from app.models.document import Document
from app.models.license import License
from app.models.notification import Notification
from app.models.permission import Permission, RolePermission
from app.models.role import Role
from app.models.setting import AppSetting
from app.models.sync_metadata import SyncMetadata
from app.models.user import User
from app.models.customer import Customer
from app.models.vendor import Vendor
from app.models.product import Product
from app.models.service import Service
from app.models.project import Project, ProjectStatus, ProjectPriority
from app.models.quotation import Quotation
from app.models.quotation_room import QuotationRoom
from app.models.quotation_line_item import QuotationLineItem

# Phase 3A
from app.models.project_site import ProjectSite
from app.models.project_stage import ProjectStage
from app.models.project_spatial import ProjectFloor, ProjectRoom, ZoneType
from app.models.project_task import ProjectTask, TaskDependency, TaskStatus
from app.models.labor import LaborCategory, LaborLog
from app.models.document import Document
from app.models.project_costing import ProjectCost
from app.models.invoice import Invoice, InvoiceItem, Payment, EWayBill, SalesReturn, SalesReturnItem
from app.models.inventory import Warehouse, InventoryItem, StockTransaction, PurchaseOrder, PurchaseOrderItem, VendorPayment, VendorBill, VendorBillItem, VendorReturn, VendorReturnItem

# Phase 4: Integrations & Communications
from app.models.integration_connection import IntegrationConnection
from app.models.communication_log import CommunicationLog
from app.models.notification_preference import NotificationPreference

__all__ = [
    "ApiUser",
    "ApiUserCompanyAccess",
    "AppSetting",
    "AuditLog",
    "Company",
    "Document",
    "License",
    "Notification",
    "Permission",
    "Role",
    "RolePermission",
    "SyncMetadata",
    "User",
    "UserCompany",
    "Customer",
    "Vendor",
    "Product",
    "Service",
    "Project",
    "Quotation",
    "QuotationRoom",
    "QuotationLineItem",
    "ProjectSite",
    "ProjectStage",
    "ProjectFloor",
    "ProjectRoom",
    "ProjectTask",
    "TaskDependency",
    "LaborCategory",
    "LaborLog",
    "Warehouse",
    "InventoryItem",
    "StockTransaction",
    "PurchaseOrder",
    "PurchaseOrderItem",
    "VendorPayment",
    "VendorBill",
    "VendorBillItem",
    "VendorReturn",
    "VendorReturnItem",
    "Invoice",
    "InvoiceItem",
    "Payment",
    "EWayBill",
    "SalesReturn",
    "SalesReturnItem",
    "IntegrationConnection",
    "CommunicationLog",
    "NotificationPreference",
]
