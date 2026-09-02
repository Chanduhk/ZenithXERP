"""
ZenithX ERP — Business Template Service
"""
import logging
import json
from typing import Dict, Any, List

from app.repositories.role_repository import SettingRepository

logger = logging.getLogger(__name__)

# Predefined templates
TEMPLATES = {
    "Interior & Exterior Contractor": {
        "settings": [
            {"key": "invoice_prefix", "value": "VIN", "category": "billing", "type": "string"},
            {"key": "boq_prefix", "value": "BOQ", "category": "billing", "type": "string"},
            {"key": "default_tax_rate", "value": "18.0", "category": "billing", "type": "float"},
        ],
        "project_categories": ["Residential Interior", "Commercial Interior", "Exterior Landscaping"],
        "document_folders": ["Quotations", "Invoices", "Site Photos", "Drawings"]
    },
    "Architecture Firm": {
        "settings": [
            {"key": "invoice_prefix", "value": "ARCH", "category": "billing", "type": "string"},
            {"key": "boq_prefix", "value": "EST", "category": "billing", "type": "string"},
            {"key": "default_tax_rate", "value": "18.0", "category": "billing", "type": "float"},
        ],
        "project_categories": ["Residential Design", "Commercial Design", "Urban Planning"],
        "document_folders": ["Renderings", "Blueprints", "Client Contracts"]
    }
}

class BusinessTemplateService:
    """Service to apply industry-specific templates during company onboarding."""
    
    def __init__(self, setting_repo: SettingRepository):
        self._setting_repo = setting_repo

    def get_available_templates(self) -> List[str]:
        """Return a list of available template names."""
        return list(TEMPLATES.keys())

    def apply_template(self, company_id: str, template_name: str) -> None:
        """Apply a business template to a company (e.g., settings, categories)."""
        if template_name not in TEMPLATES:
            logger.warning(f"Template '{template_name}' not found. Using defaults.")
            return
            
        template = TEMPLATES[template_name]
        logger.info(f"Applying template '{template_name}' to company {company_id}.")
        
        # Apply Settings
        for s in template.get("settings", []):
            self._setting_repo.upsert(
                key=s["key"],
                value=s["value"],
                category=s["category"],
                description=f"Default from {template_name} template",
                value_type=s["type"],
                company_id=company_id
            )
            
        categories = template.get("project_categories", [])
        if categories:
            self._setting_repo.upsert(
                key="project_categories",
                value=json.dumps(categories),
                category="projects",
                description=f"Project categories from {template_name} template",
                value_type="json",
                company_id=company_id,
            )
        
        folders = template.get("document_folders", [])
        if folders:
            self._setting_repo.upsert(
                key="document_folders",
                value=json.dumps(folders),
                category="documents",
                description=f"Document folders from {template_name} template",
                value_type="json",
                company_id=company_id,
            )
