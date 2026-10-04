"""
ZenithX ERP — FastAPI Boundary Entrypoint
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

import logging

from sqlalchemy.exc import IntegrityError
from fastapi.responses import JSONResponse
from fastapi import Request, status

from app.config.app_config import AppConfig
from app.logging.logger import setup_logging
from app.application import ZenithXApplication
from app.core.di_container import DIContainer

logger = logging.getLogger("app.api")

_container: DIContainer = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global _container
    logger.info("Starting up FastAPI Boundary for ZenithX ERP...")
    
    # Initialize the backend services exactly as the desktop app does
    AppConfig.initialize()
    config = AppConfig.get_instance()
    
    setup_logging(
        log_level=config.settings.LOG_LEVEL,
        log_format=config.settings.LOG_FORMAT,
        logs_dir=str(config.paths.logs_dir),
        log_max_bytes=config.settings.log_max_bytes,
        log_backup_count=config.settings.LOG_BACKUP_COUNT,
    )
    
    zenith_app = ZenithXApplication()
    
    # Log database path
    logger.info(f"Database path: {config.paths.database_file.absolute()}")

    # Headless initialization
    zenith_app._initialize_database()
    zenith_app._wire_di_container()
    
    _container = zenith_app._container
    
    # Register API-specific providers
    from app.core.providers.api_auth_provider import ApiAuthProvider
    from app.repositories.api_user_repository import ApiUserRepository
    from app.database.session import DatabaseSession
    _container.register_factory(
        ApiUserRepository,
        lambda c: ApiUserRepository(c.resolve(DatabaseSession).get_scoped_session())
    )
    _container.register_factory(
        ApiAuthProvider, 
        lambda c: ApiAuthProvider(c.resolve(ApiUserRepository))
    )
    
    from app.services.scheduler_service import SchedulerService
    zenith_app._scheduler = _container.resolve(SchedulerService)
    zenith_app._scheduler.start()
    
    app.state.container = _container
    
    logger.info("FastAPI Boundary started successfully.")
    
    yield
    
    logger.info("Shutting down FastAPI Boundary...")
    if zenith_app._scheduler:
        zenith_app._scheduler.stop()
    if _container:
        _container.clear()

app = FastAPI(
    title="ZenithX ERP API",
    version="1.0.0",
    description="RESTful API boundary for ZenithX ERP",
    lifespan=lifespan
)

@app.get("/", include_in_schema=False)
def root_redirect():
    return RedirectResponse(url="/docs")

@app.middleware("http")
async def log_origin(request: Request, call_next):
    if request.method == "OPTIONS" and request.url.path.endswith("/register"):
        logger.info(f"OPTIONS Request Origin: {request.headers.get('origin')}")
    return await call_next(request)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://tauri.localhost", "https://tauri.localhost"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(IntegrityError)
async def sqlalchemy_integrity_error_handler(request: Request, exc: IntegrityError):
    logger.error(f"Database Integrity Error: {exc.orig}")
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": "A database integrity error occurred, such as a duplicate record or missing required field.", "error": str(exc.orig)}
    )


from app.api.routers import health, auth, companies, dashboard, customers, vendors, products, services, invoices, quotations, vendor_bills, sales_returns, vendor_returns, reports, integrations, communications, notifications, backups, render, share, report_export

app.include_router(health.router, prefix="/api/v1")
app.include_router(auth.router, prefix="/api/v1/auth")
app.include_router(companies.router, prefix="/api/v1/companies")
app.include_router(dashboard.router, prefix="/api/v1/dashboard")
app.include_router(customers.router, prefix="/api/v1/customers")
app.include_router(vendors.router, prefix="/api/v1/vendors")
app.include_router(products.router, prefix="/api/v1/products")
app.include_router(services.router, prefix="/api/v1/services")
app.include_router(invoices.router, prefix="/api/v1/invoices")
app.include_router(quotations.router, prefix="/api/v1/quotations")
app.include_router(vendor_bills.router, prefix="/api/v1/vendor-bills")
app.include_router(sales_returns.router, prefix="/api/v1/sales-returns")
app.include_router(vendor_returns.router, prefix="/api/v1/vendor-returns")
app.include_router(reports.router, prefix="/api/v1/reports")
app.include_router(report_export.router, prefix="/api/v1/report-export")
app.include_router(render.router, prefix="/api/v1/render")
app.include_router(integrations.router, prefix="/api/v1/integrations")
app.include_router(communications.router, prefix="/api/v1/communications")
app.include_router(notifications.router, prefix="/api/v1/notifications")
app.include_router(backups.router, prefix="/api/v1/backups")
app.include_router(share.router, prefix="/api/v1/share")

import sys
import os
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

if getattr(sys, 'frozen', False):
    frontend_dist_path = os.path.join(sys._MEIPASS, "frontend", "dist")
    if os.path.exists(frontend_dist_path):
        assets_path = os.path.join(frontend_dist_path, "assets")
        if os.path.exists(assets_path):
            app.mount("/assets", StaticFiles(directory=assets_path), name="assets")
        
        @app.get("/print/{catchall:path}", include_in_schema=False)
        async def serve_spa(catchall: str):
            return FileResponse(os.path.join(frontend_dist_path, "index.html"))
