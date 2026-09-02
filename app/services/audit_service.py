"""
ZenithX ERP — Audit Service

Records every auditable action in the ``audit_logs`` table and publishes
domain events for cross-cutting listeners (e.g. notification service).
"""

from __future__ import annotations

import json
from typing import Any, Optional

from app.core.events import EventBus
from app.repositories.role_repository import AuditLogRepository
from app.services.base_service import BaseService


class AuditService(BaseService):
    """Centralized audit logging service.

    All modules MUST use this service (not direct repository access)
    to record auditable actions.
    """

    def __init__(self, audit_repo: AuditLogRepository) -> None:
        super().__init__("app.audit")
        self._repo = audit_repo

    def log_action(
        self,
        action: str,
        entity_type: Optional[str] = None,
        entity_id: Optional[Any] = None,
        *,
        old_value: Optional[dict[str, Any]] = None,
        new_value: Optional[dict[str, Any]] = None,
        description: Optional[str] = None,
        user_id: Optional[int] = None,
        company_id: Optional[int] = None,
        module: Optional[str] = None,
        ip_address: Optional[str] = None,
        device_info: Optional[str] = None,
    ) -> None:
        """Record an audit log entry.

        Args:
            action: The action performed (use ``AuditAction`` enum values).
            entity_type: The model/table name affected.
            entity_id: The primary key or UUID of the affected entity.
            old_value: Previous state of changed fields (serialized to JSON).
            new_value: New state of changed fields (serialized to JSON).
            description: Human-readable description.
            user_id: The user who performed the action.
            company_id: The company context.
            module: The application module (e.g. ``"auth"``).
            ip_address: Client IP address (future use).
            device_info: Device/OS information.
        """
        try:
            self._repo.log_action(
                action=action,
                entity_type=entity_type,
                entity_id=str(entity_id) if entity_id is not None else None,
                old_value=json.dumps(old_value) if old_value else None,
                new_value=json.dumps(new_value) if new_value else None,
                description=description,
                user_id=user_id,
                company_id=company_id,
                module=module,
                ip_address=ip_address,
                device_info=device_info,
            )

            # Publish domain event for listeners
            EventBus.publish(f"audit.{action}", {
                "action": action,
                "entity_type": entity_type,
                "entity_id": str(entity_id) if entity_id is not None else None,
                "user_id": user_id,
                "company_id": company_id,
            })

            self._logger.info(
                "Audit: %s %s#%s by user=%s",
                action, entity_type, entity_id, user_id,
            )

        except Exception:
            # Audit logging must never crash the application
            self._logger.exception("Failed to record audit log entry.")
