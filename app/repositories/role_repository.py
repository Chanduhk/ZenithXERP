"""
ZenithX ERP — Role, Session, AuditLog, and Setting Repositories
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session
from sqlalchemy import and_, select

from app.database.session import DatabaseSession
from app.models.audit_log import AuditLog
from app.models.role import Role
from app.models.setting import AppSetting
from app.repositories.base_repository import BaseRepository


# ── Role Repository ─────────────────────────────────────────────────────


class RoleRepository(BaseRepository[Role]):
    """Data-access layer for ``Role`` entities."""

    def __init__(self, session: Session) -> None:
        super().__init__(Role, session)

    def find_by_name(self, name: str) -> Optional[Role]:
        """Find a role by its unique name."""
        return self._find_one(Role.name == name)

    def get_system_roles(self) -> list[Role]:
        """Return all system-defined roles."""
        return self._find_many(Role.is_system_role == True)  # noqa: E712

    def get_custom_roles(self) -> list[Role]:
        """Return all user-defined (non-system) roles."""
        return self._find_many(Role.is_system_role == False)  # noqa: E712





# ── AuditLog Repository ─────────────────────────────────────────────────


class AuditLogRepository(BaseRepository[AuditLog]):
    """Data-access layer for ``AuditLog`` entries."""

    def __init__(self, session: Session) -> None:
        super().__init__(AuditLog, session)

    def get_by_entity(
        self,
        entity_type: str,
        entity_id: str,
        limit: int = 50,
    ) -> list[AuditLog]:
        """Return audit logs for a specific entity, newest first."""
        return self._find_many(
            AuditLog.entity_type == entity_type,
            AuditLog.entity_id == entity_id,
            order_by=AuditLog.created_at.desc(),
            limit=limit,
        )

    def get_by_user(self, user_id: str, limit: int = 50) -> list[AuditLog]:
        """Return audit logs for a specific user, newest first."""
        return self._find_many(
            AuditLog.user_id == user_id,
            order_by=AuditLog.created_at.desc(),
            limit=limit,
        )

    def get_by_action(self, action: str, limit: int = 50) -> list[AuditLog]:
        """Return audit logs for a specific action type."""
        return self._find_many(
            AuditLog.action == action,
            order_by=AuditLog.created_at.desc(),
            limit=limit,
        )

    def get_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        company_id: Optional[str] = None,
    ) -> list[AuditLog]:
        """Return audit logs within a date range."""
        conditions: list[Any] = [
            AuditLog.created_at >= start_date,
            AuditLog.created_at <= end_date,
        ]
        if company_id is not None:
            conditions.append(AuditLog.company_id == company_id)
        return self._find_many(
            *conditions,
            order_by=AuditLog.created_at.desc(),
        )

    def log_action(
        self,
        action: str,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        old_value: Optional[str] = None,
        new_value: Optional[str] = None,
        description: Optional[str] = None,
        user_id: Optional[str] = None,
        company_id: Optional[str] = None,
        module: Optional[str] = None,
        ip_address: Optional[str] = None,
        device_info: Optional[str] = None,
    ) -> AuditLog:
        """Create an audit log entry."""
        entry = AuditLog(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            old_value=old_value,
            new_value=new_value,
            description=description,
            user_id=user_id,
            company_id=company_id,
            module=module,
            ip_address=ip_address,
            device_info=device_info,
        )
        return self.create(entry)


# ── Setting Repository ──────────────────────────────────────────────────


class SettingRepository(BaseRepository[AppSetting]):
    """Data-access layer for ``AppSetting`` entities."""

    def __init__(self, session: Session) -> None:
        super().__init__(AppSetting, session)

    def get_by_key(
        self,
        key: str,
        company_id: Optional[str] = None,
    ) -> Optional[AppSetting]:
        """Get a setting by its key, optionally scoped to a company."""
        conditions = [AppSetting.key == key]
        if company_id is not None:
            conditions.append(AppSetting.company_id == company_id)
        else:
            conditions.append(AppSetting.company_id.is_(None))
        return self._find_one(*conditions)

    def get_by_category(
        self,
        category: str,
        company_id: Optional[str] = None,
    ) -> list[AppSetting]:
        """Get all settings in a category."""
        conditions: list[Any] = [AppSetting.category == category]
        if company_id is not None:
            conditions.append(AppSetting.company_id == company_id)
        return self._find_many(*conditions)

    def upsert(
        self,
        key: str,
        value: str,
        category: str = "general",
        value_type: str = "string",
        company_id: Optional[str] = None,
        description: Optional[str] = None,
    ) -> AppSetting:
        """Insert or update a setting."""
        existing = self.get_by_key(key, company_id=company_id)
        if existing:
            setting = self._session.get(AppSetting, existing.id)
            if setting:
                setting.value = value
                setting.value_type = value_type
                setting.category = category
                if description is not None:
                    setting.description = description
                self._session.flush()
                self._session.refresh(setting)
                self._session.expunge(setting)
                return setting
            return existing  # fallback
        else:
            new_setting = AppSetting(
                key=key,
                value=value,
                value_type=value_type,
                category=category,
                company_id=company_id,
                description=description,
            )
            return self.create(new_setting)

    def get_value(
        self,
        key: str,
        default: Optional[str] = None,
        company_id: Optional[str] = None,
    ) -> Optional[str]:
        """Get the raw string value of a setting, or *default*."""
        setting = self.get_by_key(key, company_id=company_id)
        if setting is None:
            return default
        return setting.value
