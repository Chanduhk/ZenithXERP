import pytest
from fastapi.testclient import TestClient

from app.api.main import app, _container, lifespan
from app.models.api_user import ApiUser, ApiUserCompanyAccess
from app.models.company import Company
from app.utils.crypto import hash_password

# The test client will use the main app
# We need to make sure the lifespan runs, but TestClient handles it in newer Starlette
# Let's write a fixture for the test client that initializes the DB

@pytest.fixture
def test_client(db_session, test_config):
    # Initialize container for testing
    from app.core.di_container import DIContainer
    from app.repositories.api_user_repository import ApiUserRepository
    from app.core.providers.api_auth_provider import ApiAuthProvider
    from app.services.company_service import CompanyService
    from app.repositories.company_repository import CompanyRepository
    
    container = DIContainer()
    container.register_factory(ApiUserRepository, lambda c: ApiUserRepository(db_session.get_scoped_session()))
    container.register_factory(ApiAuthProvider, lambda c: ApiAuthProvider(c.resolve(ApiUserRepository)))
    container.register_factory(CompanyRepository, lambda c: CompanyRepository(db_session.get_scoped_session()))
    container.register_factory(CompanyService, lambda c: CompanyService(c.resolve(CompanyRepository)))
    
    from app.api.dependencies import get_container
    app.dependency_overrides[get_container] = lambda: container
    
    import contextlib
    original_lifespan = app.router.lifespan_context
    
    @contextlib.asynccontextmanager
    async def mock_lifespan(app):
        yield
        
    app.router.lifespan_context = mock_lifespan
    
    # We yield the client
    with TestClient(app) as client:
        yield client
        
    app.dependency_overrides.clear()
    app.router.lifespan_context = original_lifespan

@pytest.fixture
def setup_api_user(db_session):
    session = db_session.get_scoped_session()
    
    # Create test company
    company = Company(
        name="Test Company",
        business_type="LLC",
        country="USA",
        financial_year_start="01",
        currency="USD",
        currency_symbol="$",
        date_format="YYYY-MM-DD",
        time_format="24-hour",
        language="English",
        invoice_prefix="INV",
        quotation_prefix="QTN",
        purchase_order_prefix="PO"
    )
    session.add(company)
    session.commit()
    
    # Create test API User
    password = "SecurePassword123!"
    password_hash = hash_password(password)
    api_user = ApiUser(
        username="testadmin",
        password_hash=password_hash,
        is_active=True
    )
    session.add(api_user)
    session.commit()
    
    # Grant access
    access = ApiUserCompanyAccess(
        api_user_id=api_user.id,
        company_id=company.id
    )
    session.add(access)
    session.commit()
    
    return {
        "user": api_user,
        "company": company,
        "password": password
    }

def test_login_success(test_client, setup_api_user):
    creds = setup_api_user
    response = test_client.post(
        "/api/v1/auth/token",
        data={
            "username": creds["user"].username,
            "password": creds["password"]
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

def test_login_invalid_password(test_client, setup_api_user):
    creds = setup_api_user
    response = test_client.post(
        "/api/v1/auth/token",
        data={
            "username": creds["user"].username,
            "password": "wrongpassword"
        }
    )
    assert response.status_code == 401

def test_login_invalid_username(test_client):
    response = test_client.post(
        "/api/v1/auth/token",
        data={
            "username": "unknown",
            "password": "password123"
        }
    )
    assert response.status_code == 401

def test_get_me(test_client, setup_api_user):
    creds = setup_api_user
    # 1. Login
    login_resp = test_client.post(
        "/api/v1/auth/token",
        data={"username": creds["user"].username, "password": creds["password"]}
    )
    token = login_resp.json()["access_token"]
    
    # 2. Get me
    me_resp = test_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert me_resp.status_code == 200
    me_data = me_resp.json()
    assert me_data["username"] == "testadmin"
    assert me_data["is_active"] == True

def test_get_companies(test_client, setup_api_user):
    creds = setup_api_user
    login_resp = test_client.post(
        "/api/v1/auth/token",
        data={"username": creds["user"].username, "password": creds["password"]}
    )
    token = login_resp.json()["access_token"]
    
    comp_resp = test_client.get(
        "/api/v1/companies/",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert comp_resp.status_code == 200
    comp_data = comp_resp.json()
    assert len(comp_data) == 1
    assert comp_data[0]["name"] == "Test Company"
