"""
Unit Tests for Vendor Bill CRUD in InventoryService
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from datetime import date

from app.services.inventory_service import InventoryService
from app.models.inventory import VendorBill, VendorBillItem
from app.core.exceptions import ValidationError, EntityNotFoundError


@pytest.fixture
def mock_repo():
    repo = Mock()
    repo.flush_vendor_bill = MagicMock()
    repo.commit = MagicMock()
    repo.rollback = MagicMock()
    repo.adjust_product_stock = MagicMock()
    return repo


@pytest.fixture
def service(mock_repo):
    return InventoryService(mock_repo)


VALID_ITEMS = [
    {
        "product_id": "prod-1",
        "quantity": 10,
        "purchase_cost": 100.0,
        "unit_of_measure": "Nos",
        "tax_rate": 18,
    }
]


class TestCreateVendorBill:
    def test_success(self, service, mock_repo):
        product_mock = Mock(
            id="prod-1", current_stock=0, purchase_price=0,
            unit_of_measure="Nos", tax_rate=0
        )
        product_mock.bump_version = Mock()
        mock_repo.get_product_by_id = Mock(return_value=product_mock)

        inv_item = Mock()
        inv_item.quantity_on_hand = 0.0
        mock_repo.get_inventory_item = Mock(return_value=inv_item)

        data = {
            "vendor_id": "vendor-1",
            "bill_number": "VB-001",
            "bill_date": date(2026, 1, 1),
            "items": VALID_ITEMS,
        }
        bill = service.create_vendor_bill("comp-1", data)
        assert bill.vendor_id == "vendor-1"
        assert bill.bill_number == "VB-001"
        assert bill.status == "active"
        mock_repo.flush_vendor_bill.assert_called_once()
        mock_repo.commit.assert_called_once()

    def test_missing_vendor(self, service):
        with pytest.raises(ValidationError, match="Vendor is required"):
            service.create_vendor_bill("comp-1", {"bill_number": "VB-001", "items": VALID_ITEMS})

    def test_missing_bill_number(self, service):
        with pytest.raises(ValidationError, match="Bill number is required"):
            service.create_vendor_bill("comp-1", {"vendor_id": "v-1", "items": VALID_ITEMS})

    def test_no_items(self, service):
        with pytest.raises(ValidationError, match="At least one product"):
            service.create_vendor_bill("comp-1", {"vendor_id": "v-1", "bill_number": "VB-001", "items": []})


class TestValidateVendorBillItems:
    def test_duplicate_product(self, service):
        items = [
            {"product_id": "prod-1", "quantity": 5, "purchase_cost": 10},
            {"product_id": "prod-1", "quantity": 3, "purchase_cost": 10},
        ]
        with pytest.raises(ValidationError, match="Duplicate product"):
            service._validate_vendor_bill_items(items)

    def test_negative_quantity(self, service):
        items = [{"product_id": "prod-1", "quantity": -5, "purchase_cost": 10}]
        with pytest.raises(ValidationError, match="Quantity must be greater than zero"):
            service._validate_vendor_bill_items(items)

    def test_negative_rate(self, service):
        items = [{"product_id": "prod-1", "quantity": 5, "purchase_cost": -10}]
        with pytest.raises(ValidationError, match="Rate/Cost cannot be negative"):
            service._validate_vendor_bill_items(items)

    def test_missing_product_id(self, service):
        items = [{"quantity": 5, "purchase_cost": 10}]
        with pytest.raises(ValidationError, match="Product is required"):
            service._validate_vendor_bill_items(items)

    def test_gst_out_of_range(self, service):
        items = [{"product_id": "prod-1", "quantity": 5, "purchase_cost": 10, "tax_rate": 150}]
        with pytest.raises(ValidationError, match="GST rate must be between 0 and 100"):
            service._validate_vendor_bill_items(items)


class TestDeleteVendorBill:
    def test_not_found(self, service, mock_repo):
        mock_repo.get_vendor_bill.return_value = None
        with pytest.raises(EntityNotFoundError):
            service.delete_vendor_bill("non-existent")

    def test_cancelled_bill_deletes_without_stock_reversal(self, service, mock_repo):
        """Cancelled bills delete but skip stock reversal."""
        bill = Mock()
        bill.status = "cancelled"
        bill.items = []
        mock_repo.get_vendor_bill.return_value = bill
        result = service.delete_vendor_bill("bill-1")
        assert result is True
        assert bill.is_deleted is True
        mock_repo.commit.assert_called_once()


class TestCancelVendorBill:
    def test_not_found(self, service, mock_repo):
        mock_repo.get_vendor_bill.return_value = None
        with pytest.raises(EntityNotFoundError):
            service.cancel_vendor_bill("non-existent")

    def test_already_cancelled(self, service, mock_repo):
        bill = Mock()
        bill.status = "cancelled"
        mock_repo.get_vendor_bill.return_value = bill
        with pytest.raises(ValidationError, match="already cancelled"):
            service.cancel_vendor_bill("bill-1")
