"""
ZenithX ERP — Communications, Integrations, and Notifications API & DI Tests
"""

import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.models.api_user import ApiUser, ApiUserCompanyAccess
from app.models.company import Company
from app.utils.crypto import hash_password
from app.services.integration_service import IntegrationService
from app.services.communication_service import CommunicationService
from app.services.notification_service import NotificationService


def test_real_lifespan_and_di_resolution():
    """Verify that actual FastAPI lifespan initializes app.state.container and all services resolve."""
    with TestClient(app) as client:
        assert hasattr(app.state, "container"), "app.state.container was not initialized during lifespan!"
        container = app.state.container
        assert container is not None

        # Verify services resolve from container
        integration_service = container.resolve(IntegrationService)
        assert isinstance(integration_service, IntegrationService)

        communication_service = container.resolve(CommunicationService)
        assert isinstance(communication_service, CommunicationService)

        notification_service = container.resolve(NotificationService)
        assert isinstance(notification_service, NotificationService)

        # Health endpoint
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


@pytest.fixture
def auth_setup(db_session, test_config):
    """Set up test user, company, and token with the test database session."""
    from app.core.di_container import DIContainer
    from app.repositories.api_user_repository import ApiUserRepository
    from app.repositories.company_repository import CompanyRepository
    from app.repositories.integration_repository import IntegrationRepository
    from app.repositories.notification_repository import NotificationRepository
    from app.repositories.notification_preference_repository import NotificationPreferenceRepository
    from app.repositories.communication_log_repository import CommunicationLogRepository
    from app.repositories.invoice_repository import InvoiceRepository
    from app.repositories.quotation_repository import QuotationRepository
    from app.services.company_service import CompanyService
    from app.api.dependencies import get_container, create_access_token
    import contextlib

    session = db_session.get_scoped_session()

    company = Company(
        name="Test Corp",
        business_type="LLC",
        country="USA",
        financial_year_start="01",
        currency="USD",
        currency_symbol="$",
        date_format="YYYY-MM-DD",
        time_format="24-hour",
    )
    session.add(company)
    session.flush()

    user = ApiUser(
        username="comm_test_user",
        email="comm@test.com",
        password_hash=hash_password("Password123!"),
        full_name="Communication Tester",
        is_active=True,
    )
    session.add(user)
    session.flush()

    access = ApiUserCompanyAccess(
        api_user_id=user.id,
        company_id=company.id,
    )
    session.add(access)
    session.commit()

    # Wire a container with db_session for route execution
    container = DIContainer()
    container.register_factory(ApiUserRepository, lambda c: ApiUserRepository(db_session.get_scoped_session()))
    container.register_factory(CompanyRepository, lambda c: CompanyRepository(db_session.get_scoped_session()))
    container.register_factory(CompanyService, lambda c: CompanyService(c.resolve(CompanyRepository)))
    container.register_factory(IntegrationRepository, lambda c: IntegrationRepository(db_session.get_scoped_session()))
    container.register_factory(NotificationRepository, lambda c: NotificationRepository(db_session.get_scoped_session()))
    container.register_factory(NotificationPreferenceRepository, lambda c: NotificationPreferenceRepository(db_session.get_scoped_session()))
    container.register_factory(CommunicationLogRepository, lambda c: CommunicationLogRepository(db_session.get_scoped_session()))
    container.register_factory(InvoiceRepository, lambda c: InvoiceRepository(db_session.get_scoped_session()))
    container.register_factory(QuotationRepository, lambda c: QuotationRepository(db_session.get_scoped_session()))
    from app.services.pdf_service import PDFService
    container.register_singleton(PDFService, PDFService)

    container.register_factory(IntegrationService, lambda c: IntegrationService(c.resolve(IntegrationRepository)))
    container.register_factory(
        NotificationService,
        lambda c: NotificationService(
            c.resolve(NotificationRepository),
            c.resolve(NotificationPreferenceRepository),
            c.resolve(ApiUserRepository),
        ),
    )
    container.register_factory(
        CommunicationService,
        lambda c: CommunicationService(
            c.resolve(IntegrationService),
            c.resolve(CommunicationLogRepository),
            c.resolve(InvoiceRepository),
            c.resolve(QuotationRepository),
            c.resolve(PDFService),
            c.resolve(NotificationService),
        ),
    )

    app.dependency_overrides[get_container] = lambda: container

    original_lifespan = app.router.lifespan_context

    @contextlib.asynccontextmanager
    async def mock_lifespan(app):
        yield

    app.router.lifespan_context = mock_lifespan

    token = create_access_token({"sub": user.id})

    with TestClient(app) as client:
        yield {
            "client": client,
            "company_id": company.id,
            "token": token,
            "headers": {
                "Authorization": f"Bearer {token}",
                "X-Company-ID": company.id,
            },
        }

    app.dependency_overrides.clear()
    app.router.lifespan_context = original_lifespan


def test_notifications_endpoints(auth_setup):
    client = auth_setup["client"]
    headers = auth_setup["headers"]

    # 1. Unauthenticated -> 401
    res = client.get("/api/v1/notifications/")
    assert res.status_code == 401

    # 2. Authenticated, missing X-Company-ID -> 422
    res = client.get("/api/v1/notifications/", headers={"Authorization": f"Bearer {auth_setup['token']}"})
    assert res.status_code == 422

    # 3. Unauthorized company -> 403
    res = client.get(
        "/api/v1/notifications/",
        headers={
            "Authorization": f"Bearer {auth_setup['token']}",
            "X-Company-ID": "non-existent-company-id",
        },
    )
    assert res.status_code == 403

    # 4. Valid access -> 200
    res = client.get("/api/v1/notifications/", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert "items" in data
    assert "total" in data

    # 5. Unread count -> 200
    res = client.get("/api/v1/notifications/unread-count", headers=headers)
    assert res.status_code == 200
    assert "count" in res.json()

    # 6. Preferences -> 200
    res = client.get("/api/v1/notifications/preferences", headers=headers)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_integrations_endpoints(auth_setup):
    client = auth_setup["client"]
    headers = auth_setup["headers"]

    # 1. Unauthenticated -> 401
    res = client.get("/api/v1/integrations/")
    assert res.status_code == 401

    # 2. Unauthorized company -> 403
    res = client.get(
        "/api/v1/integrations/",
        headers={
            "Authorization": f"Bearer {auth_setup['token']}",
            "X-Company-ID": "unauthorized-company",
        },
    )
    assert res.status_code == 403

    # 3. Valid access -> 200 list
    res = client.get("/api/v1/integrations/", headers=headers)
    assert res.status_code == 200
    integrations = res.json()
    assert isinstance(integrations, list)
    assert len(integrations) > 0


def test_communications_endpoints(auth_setup):
    client = auth_setup["client"]
    headers = auth_setup["headers"]

    # 1. Unauthenticated -> 401
    res = client.get("/api/v1/communications/history/invoice/inv-123")
    assert res.status_code == 401

    # 2. Unauthorized company -> 403
    res = client.get(
        "/api/v1/communications/history/invoice/inv-123",
        headers={
            "Authorization": f"Bearer {auth_setup['token']}",
            "X-Company-ID": "unauthorized-company",
        },
    )
    assert res.status_code == 403

    # 3. Valid access -> 200
    res = client.get("/api/v1/communications/history/invoice/inv-123", headers=headers)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_share_document_endpoint(auth_setup):
    client = auth_setup["client"]
    headers = auth_setup["headers"]

    # 1. Unauthenticated -> 401
    res = client.post("/api/v1/communications/share", json={"channel": "email", "document_type": "invoice", "document_id": "inv-123", "recipient": "test@example.com"})
    assert res.status_code == 401

    # 2. Unauthorized company -> 403
    res = client.post(
        "/api/v1/communications/share",
        headers={
            "Authorization": f"Bearer {auth_setup['token']}",
            "X-Company-ID": "unauthorized-company",
        },
        json={"channel": "email", "document_type": "invoice", "document_id": "inv-123", "recipient": "test@example.com"}
    )
    assert res.status_code == 403

