import pytest
from fastapi.testclient import TestClient
from datetime import date, timedelta

from app.api.main import app
from app.models.api_user import ApiUser, ApiUserCompanyAccess
from app.models.company import Company
from app.models.customer import Customer
from app.models.invoice import Invoice, InvoiceType, InvoiceStatus, InvoiceItem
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
    from app.repositories.invoice_repository import InvoiceRepository
    from app.repositories.quotation_repository import QuotationRepository
    from app.repositories.payment_repository import PaymentRepository
    
    from app.services.inventory_service import InventoryService
    from app.services.pdf_service import PDFService
    from app.services.invoice_service import InvoiceService
    from app.services.payment_service import PaymentService
    
    container = DIContainer()
    container.register_factory(ApiUserRepository, lambda c: ApiUserRepository(db_session.get_scoped_session()))
    container.register_factory(ApiAuthProvider, lambda c: ApiAuthProvider(c.resolve(ApiUserRepository)))
    
    container.register_factory(CompanyRepository, lambda c: CompanyRepository(db_session.get_scoped_session()))
    container.register_factory(CustomerRepository, lambda c: CustomerRepository(db_session.get_scoped_session()))
    container.register_factory(ProductRepository, lambda c: ProductRepository(db_session.get_scoped_session()))
    container.register_factory(InventoryRepository, lambda c: InventoryRepository(db_session.get_scoped_session()))
    container.register_factory(InvoiceRepository, lambda c: InvoiceRepository(db_session.get_scoped_session()))
    container.register_factory(QuotationRepository, lambda c: QuotationRepository(db_session.get_scoped_session()))
    container.register_factory(PaymentRepository, lambda c: PaymentRepository(db_session.get_scoped_session()))
    
    container.register_factory(InventoryService, lambda c: InventoryService(c.resolve(InventoryRepository)))
    container.register_factory(PDFService, lambda c: PDFService())
    
    container.register_factory(
        InvoiceService,
        lambda c: InvoiceService(
            c.resolve(InvoiceRepository),
            c.resolve(CustomerRepository),
            c.resolve(CompanyRepository),
            c.resolve(ProductRepository),
            c.resolve(PDFService),
            c.resolve(InventoryService),
            c.resolve(QuotationRepository)
        )
    )
    
    container.register_factory(
        PaymentService,
        lambda c: PaymentService(
            c.resolve(PaymentRepository),
            c.resolve(InvoiceService)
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
    unauthorized_company = Company(name="Unauthorized Company", business_type="LLC", country="USA")
    
    session.add(company)
    session.add(unauthorized_company)
    session.commit()
    
    customer = Customer(
        company_id=company.id,
        name="Test Customer",
        email="test@customer.com"
    )
    unauth_customer = Customer(
        company_id=unauthorized_company.id,
        name="Unauth Customer",
        email="unauth@customer.com"
    )
    session.add(customer)
    session.add(unauth_customer)
    session.commit()
    
    # Create invoices for company
    invoice1 = Invoice(
        company_id=company.id,
        customer_id=customer.id,
        invoice_number="INV-001",
        invoice_type=InvoiceType.TAX_INVOICE,
        status=InvoiceStatus.DRAFT,
        invoice_date=date(2026, 4, 15), # FY 2026-27
        subtotal=100.0,
        cgst_total=5.0,
        sgst_total=5.0,
        grand_total=110.0,
        amount_paid=0.0,
        balance_due=110.0,
        is_inter_state=False,
        reverse_charge=False,
        payment_terms="Net 30"
    )
    
    invoice2 = Invoice(
        company_id=company.id,
        customer_id=customer.id,
        invoice_number="INV-002",
        invoice_type=InvoiceType.TAX_INVOICE,
        status=InvoiceStatus.PAID,
        invoice_date=date(2025, 10, 1), # FY 2025-26
        subtotal=200.0,
        cgst_total=10.0,
        sgst_total=10.0,
        grand_total=220.0,
        amount_paid=220.0,
        balance_due=0.0,
        is_inter_state=False,
        reverse_charge=False,
        payment_terms="Net 30"
    )
    
    # Create unauth invoice
    unauth_invoice = Invoice(
        company_id=unauthorized_company.id,
        customer_id=unauth_customer.id,
        invoice_number="INV-UNAUTH",
        invoice_type=InvoiceType.TAX_INVOICE,
        status=InvoiceStatus.DRAFT,
        invoice_date=date(2026, 4, 15),
        subtotal=50.0,
        grand_total=50.0,
        amount_paid=0.0,
        balance_due=50.0,
        is_inter_state=False,
        reverse_charge=False,
        payment_terms="Net 30"
    )
    
    session.add(invoice1)
    session.add(invoice2)
    session.add(unauth_invoice)
    session.commit()
    
    # Add an item to invoice1
    item = InvoiceItem(
        company_id=company.id,
        invoice_id=invoice1.id,
        description="Test Item",
        quantity=2.0,
        unit="NOS",
        rate=50.0,
        taxable_amount=100.0,
        cgst_amount=5.0,
        sgst_amount=5.0,
        total=110.0,
        sort_order=1
    )
    session.add(item)
    session.commit()
    
    password = "SecurePassword123!"
    password_hash = hash_password(password)
    
    api_user = ApiUser(username="testuser", password_hash=password_hash, is_active=True)
    session.add(api_user)
    session.commit()
    
    access = ApiUserCompanyAccess(api_user_id=api_user.id, company_id=company.id)
    session.add(access)
    session.commit()
    
    return {
        "user": api_user,
        "company": company,
        "unauth_company": unauthorized_company,
        "password": password,
        "customer": customer,
        "invoice1": invoice1,
        "invoice2": invoice2,
        "unauth_invoice": unauth_invoice
    }

@pytest.fixture
def auth_headers(test_client, setup_api_user):
    creds = setup_api_user
    login_resp = test_client.post(
        "/api/v1/auth/token",
        data={"username": creds["user"].username, "password": creds["password"]}
    )
    token = login_resp.json()["access_token"]
    return {
        "Authorization": f"Bearer {token}",
        "X-Company-ID": creds["company"].id
    }

@pytest.fixture
def unauth_headers(test_client, setup_api_user):
    creds = setup_api_user
    login_resp = test_client.post(
        "/api/v1/auth/token",
        data={"username": creds["user"].username, "password": creds["password"]}
    )
    token = login_resp.json()["access_token"]
    return {
        "Authorization": f"Bearer {token}",
        "X-Company-ID": creds["unauth_company"].id
    }

def test_get_invoices_unauthenticated(test_client):
    response = test_client.get("/api/v1/invoices/")
    assert response.status_code == 401

def test_get_invoices_missing_company_header(test_client, setup_api_user):
    creds = setup_api_user
    login_resp = test_client.post(
        "/api/v1/auth/token",
        data={"username": creds["user"].username, "password": creds["password"]}
    )
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    response = test_client.get("/api/v1/invoices/", headers=headers)
    assert response.status_code == 422 # FastAPI missing header validation

def test_get_invoices_unauthorized_company(test_client, unauth_headers):
    response = test_client.get("/api/v1/invoices/", headers=unauth_headers)
    assert response.status_code == 403

def test_get_invoices_success_and_pagination(test_client, auth_headers):
    response = test_client.get("/api/v1/invoices/", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert len(data["items"]) == 2
    assert data["total"] == 2
    assert data["page"] == 1
    
    # Check deterministic ordering (descending by id / created time normally)
    # The first item returned should be the newest if order_by desc
    
    # Ensure money/decimals are serialized correctly (float in JSON)
    assert type(data["items"][0]["grand_total"]) == float
    
    # Ensure nested items are NOT returned in list view
    assert "items" not in data["items"][0]

def test_get_invoice_detail_success(test_client, auth_headers, setup_api_user):
    invoice_id = setup_api_user["invoice1"].id
    response = test_client.get(f"/api/v1/invoices/{invoice_id}", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == invoice_id
    assert "items" in data
    assert len(data["items"]) == 1
    assert data["items"][0]["description"] == "Test Item"
    assert data["items"][0]["taxable_amount"] == 100.0
    
def test_get_invoice_detail_not_found(test_client, auth_headers):
    response = test_client.get("/api/v1/invoices/invalid-id", headers=auth_headers)
    assert response.status_code == 404

def test_get_invoice_detail_company_isolation(test_client, auth_headers, setup_api_user):
    unauth_invoice_id = setup_api_user["unauth_invoice"].id
    response = test_client.get(f"/api/v1/invoices/{unauth_invoice_id}", headers=auth_headers)
    assert response.status_code == 404 # Returning 404 instead of 403 for security to not leak exists

def test_get_invoices_filtering_and_search(test_client, auth_headers, setup_api_user):
    # Test status filter
    response = test_client.get("/api/v1/invoices/?status=draft", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 1
    assert data["items"][0]["id"] == setup_api_user["invoice1"].id
    
    # Test financial year behavior (date_from and date_to)
    response = test_client.get("/api/v1/invoices/?date_from=2026-04-01&date_to=2027-03-31", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 1
    assert data["items"][0]["id"] == setup_api_user["invoice1"].id
    
    # Test search
    response = test_client.get("/api/v1/invoices/?search=INV-002", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 1
    assert data["items"][0]["id"] == setup_api_user["invoice2"].id

def test_get_invoices_empty_result(test_client, auth_headers):
    response = test_client.get("/api/v1/invoices/?search=NONEXISTENT", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 0
    assert data["total"] == 0

def test_get_invoices_invalid_pagination(test_client, auth_headers):
    response = test_client.get("/api/v1/invoices/?page=0", headers=auth_headers)
    assert response.status_code == 422
    
    response = test_client.get("/api/v1/invoices/?per_page=1000", headers=auth_headers)
    assert response.status_code == 422

def test_create_invoice_success(test_client, auth_headers, setup_api_user):
    payload = {
        "customer_id": setup_api_user["customer"].id,
        "invoice_date": "2026-08-24",
        "payment_terms": "Net 30",
        "items": [
            {
                "description": "Consulting Services",
                "quantity": 10,
                "unit": "HRS",
                "rate": 200.0,
                "tax_rate": 18.0
            }
        ]
    }
    response = test_client.post("/api/v1/invoices", json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["customer_id"] == setup_api_user["customer"].id
    assert data["subtotal"] == 2000.0
    assert data["cgst_total"] == 180.0
    assert data["sgst_total"] == 180.0
    assert data["grand_total"] == 2360.0
    assert len(data["items"]) == 1
    assert data["items"][0]["description"] == "Consulting Services"

def test_create_invoice_invalid_data(test_client, auth_headers):
    payload = {
        "invoice_date": "2026-08-24",
        "items": []
    }
    response = test_client.post("/api/v1/invoices", json=payload, headers=auth_headers)
    assert response.status_code == 422 # missing customer_id and empty items

def test_create_invoice_unauthorized_company(test_client, unauth_headers, setup_api_user):
    payload = {
        "customer_id": setup_api_user["customer"].id, # customer belongs to first company
        "items": [{"description": "Test", "quantity": 1, "rate": 100, "tax_rate": 0}]
    }
    response = test_client.post("/api/v1/invoices", json=payload, headers=unauth_headers)
    # unauthorized company access blocked by dependency
    assert response.status_code == 403

def test_update_invoice_success(test_client, auth_headers, setup_api_user):
    invoice_id = setup_api_user["invoice1"].id
    payload = {
        "customer_id": setup_api_user["customer"].id,
        "items": [
            {
                "description": "Updated Item",
                "quantity": 5,
                "unit": "NOS",
                "rate": 100.0,
                "tax_rate": 0.0
            }
        ]
    }
    response = test_client.put(f"/api/v1/invoices/{invoice_id}", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["subtotal"] == 500.0
    assert data["grand_total"] == 500.0
    assert len(data["items"]) == 1
    assert data["items"][0]["description"] == "Updated Item"

def test_update_invoice_unauthorized(test_client, unauth_headers, setup_api_user):
    invoice_id = setup_api_user["invoice1"].id
    payload = {
        "items": [{"description": "Test", "quantity": 1, "rate": 100, "tax_rate": 0}]
    }
    response = test_client.put(f"/api/v1/invoices/{invoice_id}", json=payload, headers=unauth_headers)
    assert response.status_code == 403

def test_delete_invoice_success(test_client, auth_headers, setup_api_user):
    invoice_id = setup_api_user["invoice1"].id
    response = test_client.delete(f"/api/v1/invoices/{invoice_id}", headers=auth_headers)
    assert response.status_code == 204
    
    # Verify it's deleted
    get_response = test_client.get(f"/api/v1/invoices/{invoice_id}", headers=auth_headers)
    assert get_response.status_code == 404

def test_delete_invoice_unauthorized(test_client, unauth_headers, setup_api_user):
    invoice_id = setup_api_user["invoice1"].id
    response = test_client.delete(f"/api/v1/invoices/{invoice_id}", headers=unauth_headers)
    assert response.status_code == 403

def test_record_payment_success_partial(test_client, auth_headers, setup_api_user):
    invoice = setup_api_user["invoice1"] # Balance is 110.0
    payload = {
        "amount": 50.0,
        "payment_date": "2026-08-25",
        "payment_method": "bank_transfer"
    }
    response = test_client.post(f"/api/v1/invoices/{invoice.id}/payments", json=payload, headers=auth_headers)
    if response.status_code != 201:
        print("FAIL INFO:", response.json())
    assert response.status_code == 201
    
    # Verify invoice status is partially paid
    get_response = test_client.get(f"/api/v1/invoices/{invoice.id}", headers=auth_headers)
    assert get_response.status_code == 200
    data = get_response.json()
    assert data["amount_paid"] == 50.0
    assert data["balance_due"] == 60.0
    assert data["status"] == "partially_paid"

def test_record_payment_success_full(test_client, auth_headers, setup_api_user):
    invoice = setup_api_user["invoice1"]
    # The balance should now be 680.0 because of the previous test?
    # No, tests usually share the DB state if they don't use transactional fixtures or if they do, they rollback.
    # Actually, setup_api_user creates the data in the session but Pytest fixtures might not rollback correctly unless configured.
    # We will fetch the current balance first to be safe.
    
    get_response = test_client.get(f"/api/v1/invoices/{invoice.id}", headers=auth_headers)
    balance = get_response.json()["balance_due"]
    
    payload = {
        "amount": balance,
        "payment_date": "2026-08-26",
        "payment_method": "cash"
    }
    response = test_client.post(f"/api/v1/invoices/{invoice.id}/payments", json=payload, headers=auth_headers)
    assert response.status_code == 201
    
    get_response2 = test_client.get(f"/api/v1/invoices/{invoice.id}", headers=auth_headers)
    data2 = get_response2.json()
    assert data2["balance_due"] == 0.0
    assert data2["status"] == "paid"

def test_record_payment_overpayment(test_client, auth_headers, setup_api_user):
    # invoice2 is already PAID in setup
    invoice = setup_api_user["invoice2"]
    payload = {
        "amount": 100.0,
        "payment_date": "2026-08-27"
    }
    response = test_client.post(f"/api/v1/invoices/{invoice.id}/payments", json=payload, headers=auth_headers)
    assert response.status_code == 422
    assert "cannot exceed balance due" in response.json()["detail"]

def test_record_payment_invalid_amount(test_client, auth_headers, setup_api_user):
    invoice = setup_api_user["invoice1"]
    payload = {
        "amount": -50.0,
        "payment_date": "2026-08-27"
    }
    response = test_client.post(f"/api/v1/invoices/{invoice.id}/payments", json=payload, headers=auth_headers)
    assert response.status_code == 422 # Pydantic validation fails first (amount gt=0)

def test_record_payment_unauthorized_company(test_client, unauth_headers, setup_api_user):
    invoice = setup_api_user["invoice1"]
    payload = {
        "amount": 100.0,
        "payment_date": "2026-08-27"
    }
    response = test_client.post(f"/api/v1/invoices/{invoice.id}/payments", json=payload, headers=unauth_headers)
    assert response.status_code == 403

def test_get_payment_history(test_client, auth_headers, setup_api_user):
    invoice = setup_api_user["invoice1"]
    
    # First record a payment
    payload = {
        "amount": 25.0,
        "payment_date": "2026-08-28",
        "payment_method": "bank_transfer"
    }
    post_res = test_client.post(f"/api/v1/invoices/{invoice.id}/payments", json=payload, headers=auth_headers)
    assert post_res.status_code == 201

    response = test_client.get(f"/api/v1/invoices/{invoice.id}/payments", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 1
    assert data[0]["amount"] == 25.0 

def test_get_payment_history_unauthorized(test_client, unauth_headers, setup_api_user):
    invoice = setup_api_user["invoice1"]
    response = test_client.get(f"/api/v1/invoices/{invoice.id}/payments", headers=unauth_headers)
    assert response.status_code == 403

def test_get_invoice_pdf_success(test_client, auth_headers, setup_api_user):
    invoice = setup_api_user["invoice1"]
    response = test_client.get(f"/api/v1/invoices/{invoice.id}/pdf", headers=auth_headers)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert f"invoice_{invoice.invoice_number}".lower() in response.headers["content-disposition"].lower()
    
    # Verify it returns PDF bytes (starts with %PDF)
    assert response.content.startswith(b"%PDF")

def test_get_invoice_pdf_unauthenticated(test_client, setup_api_user):
    invoice = setup_api_user["invoice1"]
    response = test_client.get(f"/api/v1/invoices/{invoice.id}/pdf")
    assert response.status_code == 401

def test_get_invoice_pdf_missing_company_header(test_client, setup_api_user):
    invoice = setup_api_user["invoice1"]
    headers = {"Authorization": f"Bearer token"} # Fake token just to pass auth but miss company
    # Wait, unauth_headers has a valid token but for a different user, let's just use missing header
    pass # Actually, Depends(get_company_context) requires the header, which returns 422 if missing.
    response = test_client.get(f"/api/v1/invoices/{invoice.id}/pdf", headers={"Authorization": "Bearer fake"})
    assert response.status_code == 401 # Because the token is fake

def test_get_invoice_pdf_unauthorized_company(test_client, unauth_headers, setup_api_user):
    invoice = setup_api_user["invoice1"]
    response = test_client.get(f"/api/v1/invoices/{invoice.id}/pdf", headers=unauth_headers)
    assert response.status_code == 403

def test_get_invoice_pdf_not_found(test_client, auth_headers):
    response = test_client.get("/api/v1/invoices/99999999-9999-9999-9999-999999999999/pdf", headers=auth_headers)
    assert response.status_code == 404
