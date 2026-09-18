"""
ZenithX ERP — Application Bootstrap (Headless)

Initializes configuration, logging, database connections, additive migrations,
default seed data, and wires the lightweight DI container for the backend
services and API subsystem.
"""

from __future__ import annotations

import logging
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from app.config.app_config import AppConfig
from app.core.constants import AppConstants
from app.core.di_container import DIContainer
from app.core.enums import UserRole
from app.database.engine import create_engine_factory, verify_connection
from app.database.session import DatabaseSession
from app.database.sqlite_migrator import SQLiteSchemaMigrator
from app.logging.logger import LoggingContext, setup_logging
from app.models.role import Role

# Repositories
from app.repositories.company_repository import CompanyRepository
from app.repositories.role_repository import (
    AuditLogRepository,
    RoleRepository,
    SettingRepository,
)
from app.repositories.user_repository import UserRepository
from app.repositories.customer_repository import CustomerRepository
from app.repositories.vendor_repository import VendorRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.api_user_repository import ApiUserRepository
from app.repositories.service_repository import ServiceRepository
from app.repositories.quotation_repository import QuotationRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.site_repository import SiteRepository
from app.repositories.task_repository import TaskRepository, TaskDependencyRepository
from app.repositories.labor_repository import LaborCategoryRepository, LaborLogRepository
from app.repositories.costing_repository import CostRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.inventory_repository import InventoryRepository
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.payment_repository import PaymentRepository
from app.repositories.billing_stage_repository import BillingStageRepository
from app.repositories.returns_repository import SalesReturnRepository, VendorReturnRepository
from app.repositories.integration_repository import IntegrationRepository
from app.repositories.communication_log_repository import CommunicationLogRepository
from app.repositories.notification_repository import NotificationRepository
from app.repositories.notification_preference_repository import NotificationPreferenceRepository

# Services
from app.services.audit_service import AuditService
from app.services.backup_service import CompanyBackupService
from app.services.scheduler_service import SchedulerService
from app.services.storage_service import DocumentStorageService
from app.services.business_template_service import BusinessTemplateService
from app.services.company_service import CompanyService
from app.services.company_wizard_service import CompanyWizardService
from app.services.customer_service import CustomerService
from app.services.vendor_service import VendorService
from app.services.product_service import ProductService
from app.services.service_item_service import ServiceItemService
from app.services.quotation_service import QuotationService
from app.services.project_service import ProjectService
from app.services.site_service import SiteService
from app.services.task_service import TaskService
from app.services.labor_service import LaborService
from app.services.costing_service import CostingService
from app.services.document_service import DocumentService
from app.services.inventory_service import InventoryService
from app.services.mrp_service import MRPService
from app.services.invoice_service import InvoiceService
from app.services.payment_service import PaymentService
from app.services.billing_stage_service import BillingStageService
from app.services.report_service import ReportService
from app.services.dashboard_service import DashboardService
from app.services.pdf_service import PDFService
from app.services.pdf_render_service import PDFRenderService
from app.services.upi_qr_service import UPIQRCodeService
from app.services.business_history_service import BusinessHistoryService
from app.services.return_service import SalesReturnService, VendorReturnService
from app.services.currency_rate_service import CurrencyRateService
from app.services.integration_service import IntegrationService
from app.services.communication_service import CommunicationService
from app.services.notification_service import NotificationService

logger = logging.getLogger("app.system")


class ZenithXApplication:
    """Orchestrates the headless backend application lifecycle.

    Responsibilities:
        1. Initialize configuration and logging.
        2. Create the database engine, verify integrity, and run additive migrations.
        3. Wire the DI container with all repositories and services.
        4. Seed default system data (roles, permissions, settings).
        5. Perform graceful cleanup on shutdown.
    """

    def __init__(
        self,
        env_file: Optional[str | Path] = None,
        project_root: Optional[str | Path] = None,
    ) -> None:
        self._env_file = env_file
        self._project_root = project_root
        self._container = DIContainer()
        self._db_session: Optional[DatabaseSession] = None
        self._scheduler: Optional[SchedulerService] = None

    @property
    def container(self) -> DIContainer:
        """Access the initialized dependency injection container."""
        return self._container

    def bootstrap(self) -> DIContainer:
        """Execute headless initialization and return the wired DI container."""
        self._initialize_config()
        self._initialize_logging()
        self._initialize_database()
        self._wire_di_container()
        self._seed_default_data()
        
        self._scheduler = self._container.resolve(SchedulerService)
        self._scheduler.start()
        
        logger.info(
            "%s v%s headless backend initialized successfully.",
            AppConstants.APP_NAME,
            AppConstants.VERSION_STRING,
        )
        return self._container

    def run(self) -> int:
        """Headless execution entrypoint."""
        try:
            self.bootstrap()
            return 0
        except Exception:
            logger.exception("Fatal error during backend application startup.")
            return 1
        finally:
            self._shutdown()

    # ── Initialization Steps ────────────────────────────────────────────

    def _initialize_config(self) -> None:
        """Load configuration from environment."""
        AppConfig.initialize(
            env_file=self._env_file,
            project_root=self._project_root,
        )
        logger.info("Configuration initialized.")

    def _initialize_logging(self) -> None:
        """Set up the logging subsystem."""
        config = AppConfig.get_instance()
        setup_logging(
            log_level=config.settings.LOG_LEVEL,
            log_format=config.settings.LOG_FORMAT,
            logs_dir=str(config.paths.logs_dir),
            log_max_bytes=config.settings.log_max_bytes,
            log_backup_count=config.settings.LOG_BACKUP_COUNT,
        )

    def _initialize_database(self) -> None:
        """Create the database engine, verify connection, and apply migrations."""
        config = AppConfig.get_instance()
        self._verify_or_recover_sqlite_database(config)

        engine = create_engine_factory(
            database_url=config.paths.database_url,
            echo=config.settings.DB_ECHO,
        )

        if not verify_connection(engine):
            raise RuntimeError("Database connection verification failed.")

        SQLiteSchemaMigrator(engine).migrate()
        logger.info("Database tables created/verified.")
        self._db_session = DatabaseSession(engine)
        self._container.register_instance(DatabaseSession, self._db_session)

    @staticmethod
    def _apply_business_schema_extensions(engine) -> None:
        """Backward-compatible entry point for additive SQLite schema migration."""
        SQLiteSchemaMigrator(engine).migrate()

    def _verify_or_recover_sqlite_database(self, config: AppConfig) -> None:
        """Validate the SQLite database before SQLAlchemy opens it."""
        if config.settings.DB_DRIVER != "sqlite":
            return

        database_file = config.paths.database_file
        database_file.parent.mkdir(parents=True, exist_ok=True)
        if not database_file.exists():
            logger.info("Database file does not exist yet; it will be created at %s.", database_file)
            return

        try:
            with sqlite3.connect(str(database_file)) as conn:
                result = conn.execute("PRAGMA quick_check").fetchone()
            if not result or result[0] != "ok":
                raise sqlite3.DatabaseError(f"SQLite quick_check returned {result!r}")
        except sqlite3.DatabaseError:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = config.paths.backups_dir / f"corrupt_{timestamp}_{database_file.name}"
            logger.exception("SQLite database failed startup verification. Backing it up to %s.", backup_path)
            shutil.copy2(database_file, backup_path)
            database_file.unlink(missing_ok=True)
            database_file.with_suffix(database_file.suffix + "-wal").unlink(missing_ok=True)
            database_file.with_suffix(database_file.suffix + "-shm").unlink(missing_ok=True)


    def _wire_di_container(self) -> None:
        """Register all repositories and services in the DI container."""
        db = self._container.resolve(DatabaseSession)
        self._container.register_factory(
            Session, lambda c: c.resolve(DatabaseSession).get_scoped_session()
        )

        # Repositories
        self._container.register_factory(
            UserRepository, lambda c: UserRepository(c.resolve(Session))
        )
        self._container.register_factory(
            ApiUserRepository, lambda c: ApiUserRepository(c.resolve(Session))
        )
        self._container.register_factory(
            CompanyRepository, lambda c: CompanyRepository(c.resolve(Session))
        )
        self._container.register_factory(
            RoleRepository, lambda c: RoleRepository(c.resolve(Session))
        )
        self._container.register_factory(
            AuditLogRepository, lambda c: AuditLogRepository(c.resolve(Session))
        )
        self._container.register_factory(
            SettingRepository, lambda c: SettingRepository(c.resolve(Session))
        )
        self._container.register_factory(
            CustomerRepository, lambda c: CustomerRepository(c.resolve(Session))
        )
        self._container.register_factory(
            VendorRepository, lambda c: VendorRepository(c.resolve(Session))
        )
        self._container.register_factory(
            ProductRepository, lambda c: ProductRepository(c.resolve(Session))
        )
        self._container.register_factory(
            ServiceRepository, lambda c: ServiceRepository(c.resolve(Session))
        )
        self._container.register_factory(
            QuotationRepository, lambda c: QuotationRepository(c.resolve(Session))
        )
        self._container.register_factory(
            ProjectRepository, lambda c: ProjectRepository(c.resolve(Session))
        )
        self._container.register_factory(
            SiteRepository, lambda c: SiteRepository(c.resolve(Session))
        )
        self._container.register_factory(
            TaskRepository, lambda c: TaskRepository(c.resolve(Session))
        )
        self._container.register_factory(
            TaskDependencyRepository, lambda c: TaskDependencyRepository(c.resolve(Session))
        )
        self._container.register_factory(
            LaborCategoryRepository, lambda c: LaborCategoryRepository(c.resolve(Session))
        )
        self._container.register_factory(
            LaborLogRepository, lambda c: LaborLogRepository(c.resolve(Session))
        )
        self._container.register_factory(
            CostRepository, lambda c: CostRepository(c.resolve(Session))
        )
        self._container.register_factory(
            DocumentRepository, lambda c: DocumentRepository(c.resolve(Session))
        )
        self._container.register_factory(
            InventoryRepository, lambda c: InventoryRepository(c.resolve(Session))
        )
        self._container.register_factory(
            InvoiceRepository, lambda c: InvoiceRepository(c.resolve(Session))
        )
        self._container.register_factory(
            PaymentRepository, lambda c: PaymentRepository(c.resolve(Session))
        )
        self._container.register_factory(
            BillingStageRepository, lambda c: BillingStageRepository(c.resolve(Session))
        )
        self._container.register_factory(
            SalesReturnRepository, lambda c: SalesReturnRepository(c.resolve(Session))
        )
        self._container.register_factory(
            VendorReturnRepository, lambda c: VendorReturnRepository(c.resolve(Session))
        )
        self._container.register_factory(
            IntegrationRepository, lambda c: IntegrationRepository(c.resolve(Session))
        )
        self._container.register_factory(
            CommunicationLogRepository, lambda c: CommunicationLogRepository(c.resolve(Session))
        )
        self._container.register_factory(
            NotificationRepository, lambda c: NotificationRepository(c.resolve(Session))
        )
        self._container.register_factory(
            NotificationPreferenceRepository, lambda c: NotificationPreferenceRepository(c.resolve(Session))
        )

        # Services
        self._container.register_factory(
            AuditService, lambda c: AuditService(c.resolve(AuditLogRepository))
        )
        self._container.register_singleton(
            DocumentStorageService, DocumentStorageService
        )
        self._container.register_factory(
            CompanyService, lambda c: CompanyService(c.resolve(CompanyRepository))
        )
        self._container.register_factory(
            BusinessTemplateService,
            lambda c: BusinessTemplateService(c.resolve(SettingRepository)),
        )
        self._container.register_factory(
            CompanyBackupService, lambda c: CompanyBackupService(c.resolve(DatabaseSession))
        )
        self._container.register_factory(
            SchedulerService, lambda c: SchedulerService(c.resolve(CompanyBackupService), c.resolve(SettingRepository))
        )
        self._container.register_factory(
            CompanyWizardService,
            lambda c: CompanyWizardService(
                c.resolve(CompanyService),
                c.resolve(DocumentStorageService),
                c.resolve(BusinessTemplateService),
            ),
        )
        self._container.register_factory(
            CustomerService, lambda c: CustomerService(c.resolve(CustomerRepository))
        )
        self._container.register_factory(
            VendorService, lambda c: VendorService(c.resolve(VendorRepository))
        )
        self._container.register_factory(
            ProductService, lambda c: ProductService(c.resolve(ProductRepository))
        )
        self._container.register_factory(
            ServiceItemService, lambda c: ServiceItemService(c.resolve(ServiceRepository))
        )
        self._container.register_factory(
            QuotationService,
            lambda c: QuotationService(
                c.resolve(QuotationRepository),
                c.resolve(ProjectRepository),
                c.resolve(NotificationService),
                c.resolve(PDFService),
            ),
        )
        self._container.register_factory(
            ProjectService,
            lambda c: ProjectService(
                c.resolve(ProjectRepository),
                c.resolve(SiteRepository),
            ),
        )
        self._container.register_factory(
            SiteService, lambda c: SiteService(c.resolve(SiteRepository))
        )
        self._container.register_factory(
            TaskService,
            lambda c: TaskService(
                c.resolve(TaskRepository),
                c.resolve(TaskDependencyRepository),
            ),
        )
        self._container.register_factory(
            LaborService,
            lambda c: LaborService(
                c.resolve(LaborCategoryRepository),
                c.resolve(LaborLogRepository),
            ),
        )
        self._container.register_factory(
            CostingService, lambda c: CostingService(c.resolve(CostRepository))
        )
        self._container.register_factory(
            DocumentService, lambda c: DocumentService(c.resolve(DocumentRepository))
        )
        self._container.register_factory(
            InventoryService,
            lambda c: InventoryService(
                c.resolve(InventoryRepository),
                c.resolve(NotificationService),
            ),
        )
        self._container.register_factory(
            MRPService, lambda c: MRPService(c.resolve(InventoryRepository))
        )
        self._container.register_factory(
            PDFService, lambda c: PDFService()
        )
        self._container.register_factory(
            PDFRenderService, lambda c: PDFRenderService()
        )
        self._container.register_factory(
            InvoiceService,
            lambda c: InvoiceService(
                c.resolve(InvoiceRepository),
                c.resolve(CustomerRepository),
                c.resolve(CompanyRepository),
                c.resolve(ProductRepository),
                c.resolve(PDFService),
                c.resolve(InventoryService),
                c.resolve(QuotationRepository),
            ),
        )
        self._container.register_factory(
            PaymentService,
            lambda c: PaymentService(
                c.resolve(PaymentRepository),
                c.resolve(InvoiceService),
                c.resolve(NotificationService),
            ),
        )
        self._container.register_factory(
            SalesReturnService,
            lambda c: SalesReturnService(
                c.resolve(SalesReturnRepository),
                c.resolve(InvoiceRepository),
                c.resolve(InventoryRepository),
            ),
        )
        self._container.register_factory(
            VendorReturnService,
            lambda c: VendorReturnService(
                c.resolve(VendorReturnRepository),
                c.resolve(InventoryRepository),
            ),
        )
        self._container.register_factory(
            BillingStageService,
            lambda c: BillingStageService(
                c.resolve(BillingStageRepository),
                c.resolve(ProjectRepository),
            ),
        )
        self._container.register_factory(
            ReportService, lambda c: ReportService(c.resolve(DatabaseSession))
        )
        self._container.register_factory(
            DashboardService, lambda c: DashboardService(c.resolve(Session))
        )
        self._container.register_factory(
            BusinessHistoryService,
            lambda c: BusinessHistoryService(c.resolve(DatabaseSession)),
        )
        self._container.register_singleton(UPIQRCodeService, UPIQRCodeService)
        self._container.register_singleton(CurrencyRateService, CurrencyRateService)

        self._container.register_factory(
            IntegrationService,
            lambda c: IntegrationService(c.resolve(IntegrationRepository)),
        )
        self._container.register_factory(
            NotificationService,
            lambda c: NotificationService(
                c.resolve(NotificationRepository),
                c.resolve(NotificationPreferenceRepository),
                c.resolve(ApiUserRepository),
            ),
        )
        self._container.register_factory(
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

        logger.info(
            "DI container wired with %d registrations.",
            len(self._container.registered_types),
        )

    def _seed_default_data(self) -> None:
        """Seed system roles, permissions, and default settings."""
        role_repo = self._container.resolve(RoleRepository)

        # Seed system roles if they don't exist
        for role_enum in UserRole:
            if not role_repo.exists(name=role_enum.value):
                role = Role(
                    name=role_enum.value,
                    display_name=role_enum.display_name,
                    description=f"System role: {role_enum.display_name}",
                    is_system_role=True,
                    hierarchy_level=role_enum.hierarchy_level,
                )
                role_repo.create(role)
                logger.info("Seeded system role: %s", role_enum.value)

        # Seed default settings
        setting_repo = self._container.resolve(SettingRepository)
        defaults = {
            "theme_mode": ("auto", "appearance", "Theme mode: light, dark, auto"),
            "language": ("en", "general", "Application language"),
            "date_format": ("dd-MM-yyyy", "general", "Date display format"),
            "currency": ("INR", "general", "Default currency code"),
            "auto_backup_enabled": ("true", "backup", "Enable automatic backups"),
            "backup_frequency": ("daily", "backup", "Automatic backup frequency (daily, weekly)"),
            "backup_retention_count": ("7", "backup", "Number of automatic backups to retain"),
        }
        for key, (value, category, desc) in defaults.items():
            if not setting_repo.get_by_key(key):
                setting_repo.upsert(
                    key=key,
                    value=value,
                    category=category,
                    description=desc,
                    value_type="string" if key != "auto_backup_enabled" else "bool",
                )
        logger.info("Default settings seeded.")

    # ── Shutdown ────────────────────────────────────────────────────────

    def _shutdown(self) -> None:
        """Perform graceful cleanup."""
        logger.info("Application shutting down...")
        LoggingContext.clear()

        if self._scheduler:
            self._scheduler.stop()

        if self._db_session:
            self._db_session.close_all()

        self._container.clear()
        AppConfig.reset()
        logger.info("Shutdown complete.")
