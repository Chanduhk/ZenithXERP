import pytest
from httpx import AsyncClient
from datetime import date
from fastapi import status
from fastapi.testclient import TestClient

from app.api.main import app
from app.models.api_user import ApiUser, ApiUserCompanyAccess
from app.models.company import Company
from app.models.customer import Customer
from app.utils.crypto import hash_password

@pytest.fixture
def test_client(db_session, test_config):
    from app.core.di_container import DIContainer
    from app.repositories.api_user_repository import ApiUserRepository
    from app.core.providers.api_auth_provider import ApiAuthProvider
    
    from app.repositories.company_repository import CompanyRepository
    from app.repositories.customer_repository import CustomerRepository
    from app.repositories.product_repository import ProductRepository
    from app.repositories.inventory_repository import InventoryRepository
    from app.repositories.payment_repository import PaymentRepository
    
    from app.services.inventory_service import InventoryService
    from app.services.pdf_service import PDFService
    from app.services.payment_service import PaymentService
    
    from app.repositories.vendor_repository import VendorRepository
    from app.services.vendor_service import VendorService
    from app.services.product_service import ProductService
    
    container = DIContainer()
    container.register_factory(ApiUserRepository, lambda c: ApiUserRepository(db_session.get_scoped_session()))
    container.register_factory(ApiAuthProvider, lambda c: ApiAuthProvider(c.resolve(ApiUserRepository)))
    
    container.register_factory(CompanyRepository, lambda c: CompanyRepository(db_session.get_scoped_session()))
    container.register_factory(CustomerRepository, lambda c: CustomerRepository(db_session.get_scoped_session()))
    container.register_factory(ProductRepository, lambda c: ProductRepository(db_session.get_scoped_session()))
    container.register_factory(InventoryRepository, lambda c: InventoryRepository(db_session.get_scoped_session()))
    container.register_factory(PaymentRepository, lambda c: PaymentRepository(db_session.get_scoped_session()))
    container.register_factory(VendorRepository, lambda c: VendorRepository(db_session.get_scoped_session()))
    
    container.register_factory(InventoryService, lambda c: InventoryService(c.resolve(InventoryRepository)))
    container.register_factory(PDFService, lambda c: PDFService())
    
    container.register_factory(VendorService, lambda c: VendorService(c.resolve(VendorRepository)))
    container.register_factory(ProductService, lambda c: ProductService(c.resolve(ProductRepository)))
    
    # We do not have a dedicated VendorBillService, it's handled by InventoryService in this version
    
    container.register_factory(
        PaymentService,
        lambda c: PaymentService(
            c.resolve(PaymentRepository),
            # PaymentService might depend on InvoiceService, but we only need InventoryService for vendor bills maybe? Let's check dependencies if needed. For now just provide InventoryService.
            c.resolve(InventoryService)
        )
    )
    
    from app.api.dependencies import get_container
    app.dependency_overrides[get_container] = lambda: container
    
    import contextlib
    original_lifespan = app.router.lifespan_context
    
    @contextlib.asynccontextmanager
    async def mock_lifespan(app):
        yield
        
    app.router.lifespan_context = mock_lifespan
    
    with TestClient(app) as client:
        yield client
        
    app.dependency_overrides.clear()
    app.router.lifespan_context = original_lifespan

@pytest.fixture
def setup_api_user(db_session):
    session = db_session.get_scoped_session()
    
    company = Company(name="Test Company", business_type="LLC", country="USA")
    session.add(company)
    session.commit()
    
    user = ApiUser(
        username="test_vb",
        password_hash=hash_password("password123")
    )
    session.add(user)
    session.commit()
    
    access = ApiUserCompanyAccess(
        api_user_id=user.id,
        company_id=company.id
    )
    session.add(access)
    session.commit()
    
    return {
        "company_id": str(company.id),
        "username": "test_vb",
        "password": "password123"
    }

def test_vendor_bill_crud(test_client: TestClient, setup_api_user: dict):
    company_id = setup_api_user["company_id"]
    
    # Login to get token
    login_resp = test_client.post(
        "/api/v1/auth/token",
        data={"username": setup_api_user["username"], "password": setup_api_user["password"]}
    )
    token = login_resp.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}", "X-Company-Id": company_id}
    
    client = test_client

    # 1. First, create a vendor
    vendor_data = {
        "name": "Test Vendor",
        "email": "vendor@test.com",
        "company_name": "Test Vendor Co",
        "currency": "INR",
        "billing_address": "Test Address",
        "shipping_address": "Test Address",
        "gst_treatment": "registered",
        "gstin": "29ABCDE1234F1Z5",
        "status": "active"
    }
    resp = client.post("/api/v1/vendors/", json=vendor_data, headers=auth_headers)
    assert resp.status_code == status.HTTP_201_CREATED, resp.text
    vendor_id = resp.json()["id"]

    # 2. Create a product
    product_data = {
        "name": "Test Product VB",
        "sku": "TP-VB-001",
        "type": "goods",
        "selling_price": 100.0,
        "purchase_price": 50.0,
        "tax_rate": 18.0,
        "status": "active",
        "track_inventory": True,
        "unit_of_measure": "Nos"
    }
    resp = client.post("/api/v1/products/", json=product_data, headers=auth_headers)
    assert resp.status_code == status.HTTP_201_CREATED, resp.text
    product_id = resp.json()["id"]

    # 3. Create a Vendor Bill
    bill_data = {
        "vendor_id": vendor_id,
        "bill_number": "VB-1001",
        "bill_date": date.today().isoformat(),
        "supplier_gstin": "29ABCDE1234F1Z5",
        "items": [
            {
                "product_id": product_id,
                "quantity": 10,
                "purchase_cost": 50.0,
                "tax_rate": 18.0,
                "uom": "Nos"
            }
        ]
    }
    resp = client.post("/api/v1/vendor-bills/", json=bill_data, headers=auth_headers)
    assert resp.status_code == status.HTTP_201_CREATED, resp.text
    bill = resp.json()
    bill_id = bill["id"]
    
    # Assert calculations (10 * 50 = 500. Tax = 500 * 18% = 90. Total = 590)
    assert bill["taxable_amount"] == 500.0
    assert bill["tax_amount"] == 90.0
    assert bill["total_amount"] == 590.0
    assert bill["balance_due"] == 590.0

    # 4. Preview calculation
    preview_data = {
        "vendor_id": vendor_id,
        "bill_number": "PREVIEW-100",
        "bill_date": date.today().isoformat(),
        "items": [
            {
                "product_id": product_id,
                "quantity": 20,
                "purchase_cost": 50.0,
                "tax_rate": 18.0,
                "uom": "Nos"
            }
        ]
    }
    resp = client.post("/api/v1/vendor-bills/preview", json=preview_data, headers=auth_headers)
    assert resp.status_code == status.HTTP_200_OK, resp.text
    preview_bill = resp.json()
    assert preview_bill["id"] == "preview_id"
    assert preview_bill["taxable_amount"] == 1000.0
    assert preview_bill["tax_amount"] == 180.0
    assert preview_bill["total_amount"] == 1180.0
    assert preview_bill["balance_due"] == 1180.0

    # 5. Record Payment
    payment_data = {
        "payment_date": date.today().isoformat(),
        "amount": 90.0,
        "payment_method": "cash",
        "reference_number": "PAY-123"
    }
    resp = client.post(f"/api/v1/vendor-bills/{bill_id}/payments", json=payment_data, headers=auth_headers)
    assert resp.status_code == status.HTTP_200_OK, resp.text

    # 6. Fetch Bill and Verify Payment State
    resp = client.get(f"/api/v1/vendor-bills/{bill_id}", headers=auth_headers)
    assert resp.status_code == status.HTTP_200_OK, resp.text
    updated_bill = resp.json()
    assert updated_bill["amount_paid"] == 90.0
    assert updated_bill["balance_due"] == 500.0
    assert updated_bill["payment_status"] == "partially_paid"

    # 7. Delete Bill
    resp = client.delete(f"/api/v1/vendor-bills/{bill_id}", headers=auth_headers)
    assert resp.status_code == status.HTTP_204_NO_CONTENT, resp.text
    
    # Verify deletion
    resp = client.get(f"/api/v1/vendor-bills/{bill_id}", headers=auth_headers)
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.text
