"""
ZenithX ERP — Document Storage Service
"""

import logging
from pathlib import Path
from typing import Optional

from app.config.app_config import AppConfig
from app.core.exceptions import ServiceError

logger = logging.getLogger(__name__)

class DocumentStorageService:
    """Manages files, invoices, and documents for companies."""

    def __init__(self, base_path: Optional[str] = None):
        if not base_path:
            self.base_path = AppConfig.get_instance().paths.documents_dir / "storage"
        else:
            self.base_path = Path(base_path)

    def initialize_company_storage(self, company_id: str, template: str = "Custom") -> bool:
        """Create the default folder structure for a new company."""
        tenant_path = self.base_path / f"tenant_{company_id}"
        
        folders = [
            "documents",
            "invoices",
            "images",
            "backups",
            "exports",
            "temp"
        ]
        
        # Add template-specific folders
        if template in ["Interior And Exterior Designer", "Interior & Exterior Contractor", "Construction Company", "Architecture Firm"]:
            folders.extend(["projects", "drawings", "estimates", "site_photos"])
        
        try:
            for folder in folders:
                folder_path = tenant_path / folder
                folder_path.mkdir(parents=True, exist_ok=True)
            logger.info("Initialized storage for company %s with template '%s'.", company_id, template)
            return True
        except Exception as exc:
            logger.exception("Failed to initialize company storage for company %s.", company_id)
            raise ServiceError(
                "Company storage could not be initialized.",
                user_message=(
                    "The company was created, but its document folders could not be prepared. "
                    "Check folder permissions and try opening the company profile again."
                ),
            ) from exc
