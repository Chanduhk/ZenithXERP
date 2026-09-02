import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.models.api_user import ApiUser, ApiUserCompanyAccess
from app.models.company import Company
from app.utils.crypto import hash_password

@pytest.fixture
def test_client(db_session, test_config):
    from app.core.di_container import DIContainer
    from app.repositories.api_user_repository import ApiUserRepository
    from app.core.providers.api_auth_provider import ApiAuthProvider
    from app.services.company_service import CompanyService
    from app.repositories.company_repository import CompanyRepository
    
    from app.repositories.customer_repository import CustomerRepository
    from app.repositories.vendor_repository import VendorRepository
    from app.repositories.product_repository import ProductRepository
    from app.repositories.service_repository import ServiceRepository
    
    from app.services.customer_service import CustomerService
    from app.services.vendor_service import VendorService
    from app.services.product_service import ProductService
    from app.services.service_item_service import ServiceItemService
    
    container = DIContainer()
    container.register_factory(ApiUserRepository, lambda c: ApiUserRepository(db_session.get_scoped_session()))
    container.register_factory(ApiAuthProvider, lambda c: ApiAuthProvider(c.resolve(ApiUserRepository)))
    container.register_factory(CompanyRepository, lambda c: CompanyRepository(db_session.get_scoped_session()))
    container.register_factory(CompanyService, lambda c: CompanyService(c.resolve(CompanyRepository)))
    
    container.register_factory(CustomerRepository, lambda c: CustomerRepository(db_session.get_scoped_session()))
    container.register_factory(VendorRepository, lambda c: VendorRepository(db_session.get_scoped_session()))
    container.register_factory(ProductRepository, lambda c: ProductRepository(db_session.get_scoped_session()))
    container.register_factory(ServiceRepository, lambda c: ServiceRepository(db_session.get_scoped_session()))
    
    container.register_factory(CustomerService, lambda c: CustomerService(c.resolve(CustomerRepository)))
    container.register_factory(VendorService, lambda c: VendorService(c.resolve(VendorRepository)))
    container.register_factory(ProductService, lambda c: ProductService(c.resolve(ProductRepository)))
    container.register_factory(ServiceItemService, lambda c: ServiceItemService(c.resolve(ServiceRepository)))
    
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
        "password": password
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

def test_customers_crud_and_isolation(test_client, auth_headers, unauth_headers):
    create_data = {
        "name": "ACME Corp",
        "email": "contact@acmecorp.com"
    }
    response = test_client.post("/api/v1/customers/", json=create_data, headers=auth_headers)
    assert response.status_code == 201
    customer = response.json()
    assert customer["name"] == "ACME Corp"
    assert customer["email"] == "contact@acmecorp.com"
    customer_id = customer["id"]

    response = test_client.get(f"/api/v1/customers/{customer_id}", headers=auth_headers)
    assert response.status_code == 200

    response = test_client.get(f"/api/v1/customers/{customer_id}", headers=unauth_headers)
    assert response.status_code == 403

    update_data = {"name": "ACME Corporation", "credit_limit": 50000.0}
    response = test_client.put(f"/api/v1/customers/{customer_id}", json=update_data, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["name"] == "ACME Corporation"
    assert response.json()["credit_limit"] == 50000.0

    response = test_client.get("/api/v1/customers/?search=acme", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert any(c["id"] == customer_id for c in data["items"])

    response = test_client.delete(f"/api/v1/customers/{customer_id}", headers=auth_headers)
    assert response.status_code == 204
    
    response = test_client.get(f"/api/v1/customers/{customer_id}", headers=auth_headers)
    assert response.status_code == 404

def test_vendors_crud_and_isolation(test_client, auth_headers, unauth_headers):
    create_data = {
        "name": "Global Supplies",
        "vendor_type": "supplier",
        "email": "sales@globalsupplies.com"
    }
    response = test_client.post("/api/v1/vendors/", json=create_data, headers=auth_headers)
    assert response.status_code == 201
    vendor = response.json()
    assert vendor["name"] == "Global Supplies"
    vendor_id = vendor["id"]

    response = test_client.get(f"/api/v1/vendors/{vendor_id}", headers=unauth_headers)
    assert response.status_code == 403

    response = test_client.put(f"/api/v1/vendors/{vendor_id}", json={"name": "Global Supplies LLC"}, headers=auth_headers)
    assert response.status_code == 200

    response = test_client.delete(f"/api/v1/vendors/{vendor_id}", headers=auth_headers)
    assert response.status_code == 204

def test_products_crud_and_isolation(test_client, auth_headers, unauth_headers):
    create_data = {
        "name": "Steel Pipe",
        "sku": "PIPE-001",
        "selling_price": 100.50,
        "opening_stock": 50.0
    }
    response = test_client.post("/api/v1/products/", json=create_data, headers=auth_headers)
    assert response.status_code == 201
    product = response.json()
    assert product["name"] == "Steel Pipe"
    assert product["current_stock"] == 50.0 
    product_id = product["id"]

    response = test_client.get(f"/api/v1/products/{product_id}", headers=unauth_headers)
    assert response.status_code == 403

    response = test_client.post("/api/v1/products/", json=create_data, headers=auth_headers)
    assert response.status_code == 409

    response = test_client.delete(f"/api/v1/products/{product_id}", headers=auth_headers)
    assert response.status_code == 204

def test_services_crud_and_isolation(test_client, auth_headers, unauth_headers):
    create_data = {
        "name": "Consulting",
        "selling_price": 1500.0,
        "unit_of_measure": "Hours"
    }
    response = test_client.post("/api/v1/services/", json=create_data, headers=auth_headers)
    assert response.status_code == 201
    service = response.json()
    assert service["name"] == "Consulting"
    service_id = service["id"]

    response = test_client.get(f"/api/v1/services/{service_id}", headers=unauth_headers)
    assert response.status_code == 403

    response = test_client.put(f"/api/v1/services/{service_id}", json={"name": "Expert Consulting"}, headers=auth_headers)
    assert response.status_code == 200

    response = test_client.delete(f"/api/v1/services/{service_id}", headers=auth_headers)
    assert response.status_code == 204
