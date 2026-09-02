import pytest
from fastapi.testclient import TestClient
from datetime import date

from app.api.main import app
from app.models.api_user import ApiUser, ApiUserCompanyAccess
from app.models.company import Company
from app.models.customer import Customer
from app.models.quotation import Quotation, QuotationStatus, DocumentType
from app.models.quotation_line_item import QuotationLineItem, LineItemType
from app.models.quotation_room import QuotationRoom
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
    from app.repositories.project_repository import ProjectRepository
    
    from app.services.inventory_service import InventoryService
    from app.services.pdf_service import PDFService
    from app.services.invoice_service import InvoiceService
    from app.services.payment_service import PaymentService
    from app.services.quotation_service import QuotationService
    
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
    container.register_factory(ProjectRepository, lambda c: ProjectRepository(db_session.get_scoped_session()))
    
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

    container.register_factory(
        QuotationService,
        lambda c: QuotationService(
            c.resolve(QuotationRepository),
            c.resolve(ProjectRepository)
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
    session.add(customer)
    session.commit()
    
    quotation = Quotation(
        company_id=company.id,
        customer_id=customer.id,
        document_number="QT-001",
        document_type=DocumentType.QUOTATION,
        status=QuotationStatus.DRAFT,
        document_date=date(2026, 4, 15),
        subtotal=100.0,
        tax_total=18.0,
        discount=0.0,
        grand_total=118.0
    )
    
    unauth_quotation = Quotation(
        company_id=unauthorized_company.id,
        customer_id=customer.id,
        document_number="QT-UNAUTH",
        document_type=DocumentType.QUOTATION,
        status=QuotationStatus.DRAFT,
        document_date=date(2026, 4, 15),
        subtotal=50.0,
        tax_total=0.0,
        discount=0.0,
        grand_total=50.0
    )
    
    session.add(quotation)
    session.add(unauth_quotation)
    session.commit()
    
    room = QuotationRoom(
        company_id=company.id,
        quotation_id=quotation.id,
        name="Main Room",
        sort_order=1
    )
    session.add(room)
    session.commit()

    item = QuotationLineItem(
        company_id=company.id,
        room_id=room.id,
        item_type=LineItemType.PRODUCT,
        description="Test Item",
        quantity=2.0,
        unit="Nos",
        unit_cost=40.0,
        markup_percentage=25.0,
        unit_price=50.0,
        tax_rate=18.0,
        total=118.0,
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
        "quotation": quotation,
        "unauth_quotation": unauth_quotation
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

def test_get_quotations_success(test_client, auth_headers):
    response = test_client.get("/api/v1/quotations", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert len(data["items"]) == 1
    assert data["total"] == 1
    assert data["items"][0]["document_number"] == "QT-001"

def test_get_quotation_detail_success(test_client, auth_headers, setup_api_user):
    q_id = setup_api_user["quotation"].id
    response = test_client.get(f"/api/v1/quotations/{q_id}", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == q_id
    assert "rooms" in data
    assert len(data["rooms"]) == 1
    assert data["rooms"][0]["name"] == "Main Room"
    assert len(data["rooms"][0]["line_items"]) == 1

def test_get_quotation_unauthorized_company(test_client, auth_headers, setup_api_user):
    q_id = setup_api_user["unauth_quotation"].id
    response = test_client.get(f"/api/v1/quotations/{q_id}", headers=auth_headers)
    assert response.status_code == 404

def test_create_quotation_success(test_client, auth_headers, setup_api_user):
    payload = {
        "customer_id": setup_api_user["customer"].id,
        "document_type": "quotation",
        "items": [
            {
                "description": "New Item",
                "quantity": 10,
                "unit": "Nos",
                "unit_price": 200.0,
                "tax_rate": 18.0
            }
        ]
    }
    response = test_client.post("/api/v1/quotations", json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["customer_id"] == setup_api_user["customer"].id
    assert data["subtotal"] == 2000.0
    assert data["tax_total"] == 360.0
    assert data["grand_total"] == 2360.0
    assert len(data["rooms"]) == 1
    assert data["rooms"][0]["name"] == "Quotation Items"

def test_update_quotation_success(test_client, auth_headers, setup_api_user):
    q_id = setup_api_user["quotation"].id
    payload = {
        "customer_id": setup_api_user["customer"].id,
        "items": [
            {
                "description": "Updated Item",
                "quantity": 5,
                "unit": "Nos",
                "unit_price": 100.0,
                "tax_rate": 0.0
            }
        ]
    }
    response = test_client.put(f"/api/v1/quotations/{q_id}", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["subtotal"] == 500.0
    assert data["grand_total"] == 500.0
    assert data["rooms"][0]["line_items"][0]["description"] == "Updated Item"

def test_delete_quotation_success(test_client, auth_headers, setup_api_user):
    q_id = setup_api_user["quotation"].id
    response = test_client.delete(f"/api/v1/quotations/{q_id}", headers=auth_headers)
    assert response.status_code == 204
    
    get_response = test_client.get(f"/api/v1/quotations/{q_id}", headers=auth_headers)
    assert get_response.status_code == 404

def test_duplicate_quotation_success(test_client, auth_headers, setup_api_user):
    q_id = setup_api_user["quotation"].id
    response = test_client.post(f"/api/v1/quotations/{q_id}/duplicate", headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["id"] != q_id
    assert data["subtotal"] == setup_api_user["quotation"].subtotal
    assert data["document_number"] != setup_api_user["quotation"].document_number

def test_convert_to_invoice_success(test_client, auth_headers, setup_api_user):
    q_id = setup_api_user["quotation"].id
    response = test_client.post(f"/api/v1/quotations/{q_id}/convert-to-invoice", headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["customer_id"] == setup_api_user["customer"].id
    assert data["subtotal"] == setup_api_user["quotation"].subtotal
    
    # Check if quotation is now CONVERTED
    q_response = test_client.get(f"/api/v1/quotations/{q_id}", headers=auth_headers)
    assert q_response.status_code == 200
    assert q_response.json()["status"] == "converted_to_invoice"

def test_get_quotation_pdf_success(test_client, auth_headers, setup_api_user):
    q = setup_api_user["quotation"]
    response = test_client.get(f"/api/v1/quotations/{q.id}/pdf", headers=auth_headers)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert f"quotation_{q.document_number}".lower() in response.headers["content-disposition"].lower()
    assert response.content.startswith(b"%PDF")
