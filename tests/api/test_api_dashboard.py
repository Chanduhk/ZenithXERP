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
    from app.services.dashboard_service import DashboardService
    
    container = DIContainer()
    container.register_factory(ApiUserRepository, lambda c: ApiUserRepository(db_session.get_scoped_session()))
    container.register_factory(ApiAuthProvider, lambda c: ApiAuthProvider(c.resolve(ApiUserRepository)))
    container.register_factory(CompanyRepository, lambda c: CompanyRepository(db_session.get_scoped_session()))
    container.register_factory(CompanyService, lambda c: CompanyService(c.resolve(CompanyRepository)))
    container.register_factory(DashboardService, lambda c: DashboardService(db_session.get_scoped_session()))
    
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
    
    # Create test company
    company = Company(
        name="Dashboard Test Company",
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
    
    # Create an unauthorized company
    unauthorized_company = Company(
        name="Unauthorized Company",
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
    session.add(unauthorized_company)
    session.commit()
    
    password = "SecurePassword123!"
    password_hash = hash_password(password)
    api_user = ApiUser(
        username="dashadmin",
        password_hash=password_hash,
        is_active=True
    )
    session.add(api_user)
    session.commit()
    
    access = ApiUserCompanyAccess(
        api_user_id=api_user.id,
        company_id=company.id
    )
    session.add(access)
    session.commit()
    
    return {
        "user": api_user,
        "company": company,
        "unauth_company": unauthorized_company,
        "password": password
    }

def test_get_dashboard_metrics_success(test_client, setup_api_user):
    creds = setup_api_user
    login_resp = test_client.post(
        "/api/v1/auth/token",
        data={"username": creds["user"].username, "password": creds["password"]}
    )
    token = login_resp.json()["access_token"]
    
    resp = test_client.get(
        "/api/v1/dashboard/metrics",
        headers={
            "Authorization": f"Bearer {token}",
            "X-Company-ID": creds["company"].id
        }
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "revenue" in data
    assert "todays_sales" in data

def test_get_dashboard_metrics_unauthorized_company(test_client, setup_api_user):
    creds = setup_api_user
    login_resp = test_client.post(
        "/api/v1/auth/token",
        data={"username": creds["user"].username, "password": creds["password"]}
    )
    token = login_resp.json()["access_token"]
    
    resp = test_client.get(
        "/api/v1/dashboard/metrics",
        headers={
            "Authorization": f"Bearer {token}",
            "X-Company-ID": creds["unauth_company"].id
        }
    )
    assert resp.status_code == 403

def test_get_dashboard_metrics_missing_company_header(test_client, setup_api_user):
    creds = setup_api_user
    login_resp = test_client.post(
        "/api/v1/auth/token",
        data={"username": creds["user"].username, "password": creds["password"]}
    )
    token = login_resp.json()["access_token"]
    
    resp = test_client.get(
        "/api/v1/dashboard/metrics",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )
    assert resp.status_code == 422
