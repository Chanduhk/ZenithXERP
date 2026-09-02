"""
ZenithX ERP — Base Repository

Generic CRUD repository that all concrete repositories extend.
Provides type-safe, session-managed data access with pagination,
soft-delete, and filtering.

Usage:
    class UserRepository(BaseRepository[User]):
        def __init__(self, session: Session):
            super().__init__(User, session)

        def find_by_email(self, email: str) -> Optional[User]:
            return self._find_one(User.email == email)
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Generic, Optional, TypeVar

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.core.result import PaginatedResult
from app.database.base_entity import BaseEntity

T = TypeVar("T", bound=BaseEntity)

logger = logging.getLogger("app.database.repository")


class BaseRepository(Generic[T]):
    """Generic repository providing CRUD operations for a model type.

    All database access in the application MUST go through a repository.
    Direct session/query usage in services or controllers is forbidden.

    Args:
        model_class: The SQLAlchemy model class this repository manages.
        session: The SQLAlchemy ``Session`` instance.
    """

    def __init__(self, model_class: type[T], session: Session) -> None:
        self._model = model_class
        self._session = session

    # ── Read Operations ─────────────────────────────────────────────────

    def get_by_id(self, entity_id: str, include_deleted: bool = False) -> Optional[T]:
        """Retrieve a single entity by primary key.

        Args:
            entity_id: The primary key value (UUID string).
            include_deleted: If ``True``, include soft-deleted records.

        Returns:
            The entity, or ``None`` if not found.
        """
        entity = self._session.get(self._model, entity_id)
        if entity is None:
            return None
        if not include_deleted and getattr(entity, "is_deleted", False):
            return None
        return entity

    def get_all(
        self,
        page: int = 1,
        per_page: int = 25,
        include_deleted: bool = False,
        order_by: Optional[Any] = None,
        **filters: Any,
    ) -> PaginatedResult[T]:
        """Retrieve a paginated list of entities."""
        per_page = min(per_page, 100)
        offset = (page - 1) * per_page

        stmt = select(self._model)

        if not include_deleted and hasattr(self._model, "is_deleted"):
            stmt = stmt.where(self._model.is_deleted == False)  # noqa: E712

        for key, value in filters.items():
            if hasattr(self._model, key) and value is not None:
                stmt = stmt.where(getattr(self._model, key) == value)

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = self._session.execute(count_stmt).scalar() or 0

        if order_by is not None:
            stmt = stmt.order_by(order_by)
        else:
            stmt = stmt.order_by(self._model.id.desc())

        stmt = stmt.offset(offset).limit(per_page)
        items = list(self._session.execute(stmt).scalars().all())

        return PaginatedResult(
            items=items,
            total=total,
            page=page,
            per_page=per_page,
        )

    # ── Write Operations ────────────────────────────────────────────────

    def create(self, entity: T) -> T:
        """Persist a new entity."""
        try:
            self._session.add(entity)
            self._session.commit()
            self._session.refresh(entity)
        except Exception:
            self._session.rollback()
            raise
        logger.debug(
            "Created %s(id=%s).", self._model.__name__, entity.id
        )
        return entity

    def update(self, entity: T) -> T:
        """Update an existing entity."""
        try:
            if entity not in self._session:
                merged = self._session.merge(entity)
            else:
                merged = entity
            self._session.commit()
            self._session.refresh(merged)
        except Exception:
            self._session.rollback()
            raise
        logger.debug(
            "Updated %s(id=%s).", self._model.__name__, merged.id
        )
        return merged

    def soft_delete(self, entity_id: str) -> bool:
        """Mark an entity as deleted without removing from the database."""
        try:
            entity = self._session.get(self._model, entity_id)
            if entity is None or getattr(entity, "is_deleted", True):
                return False
            entity.is_deleted = True  # type: ignore[attr-defined]
            entity.deleted_at = datetime.now(timezone.utc)  # type: ignore[attr-defined]
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        logger.debug(
            "Soft-deleted %s(id=%s).", self._model.__name__, entity_id
        )
        return True

    def restore(self, entity_id: str) -> bool:
        """Restore a soft-deleted entity."""
        try:
            entity = self._session.get(self._model, entity_id)
            if entity is None or not getattr(entity, "is_deleted", False):
                return False
            entity.is_deleted = False  # type: ignore[attr-defined]
            entity.deleted_at = None  # type: ignore[attr-defined]
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        logger.debug(
            "Restored %s(id=%s).", self._model.__name__, entity_id
        )
        return True

    def hard_delete(self, entity_id: str) -> bool:
        """Permanently remove an entity from the database."""
        try:
            entity = self._session.get(self._model, entity_id)
            if entity is None:
                return False
            self._session.delete(entity)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        logger.warning(
            "Hard-deleted %s(id=%s).", self._model.__name__, entity_id
        )
        return True

    def bulk_create(self, entities: list[T]) -> list[T]:
        """Persist multiple entities in a single transaction."""
        try:
            self._session.add_all(entities)
            self._session.commit()
            for entity in entities:
                self._session.refresh(entity)
        except Exception:
            self._session.rollback()
            raise
        logger.debug(
            "Bulk-created %d %s records.",
            len(entities),
            self._model.__name__,
        )
        return entities

    # ── Query Helpers ───────────────────────────────────────────────────

    def exists(self, include_deleted: bool = False, **kwargs: Any) -> bool:
        """Return ``True`` if a record matching *kwargs* exists."""
        stmt = select(func.count(self._model.id))
        if not include_deleted and hasattr(self._model, "is_deleted"):
            stmt = stmt.where(self._model.is_deleted == False)  # noqa: E712
        for key, value in kwargs.items():
            if hasattr(self._model, key):
                stmt = stmt.where(getattr(self._model, key) == value)
        count = self._session.execute(stmt).scalar() or 0
        return count > 0

    def count(self, include_deleted: bool = False, **kwargs: Any) -> int:
        """Return the count of records matching *kwargs*."""
        stmt = select(func.count(self._model.id))
        if not include_deleted and hasattr(self._model, "is_deleted"):
            stmt = stmt.where(self._model.is_deleted == False)  # noqa: E712
        for key, value in kwargs.items():
            if hasattr(self._model, key):
                stmt = stmt.where(getattr(self._model, key) == value)
        return self._session.execute(stmt).scalar() or 0

    # ── Protected Helpers ───────────────────────────────────────────────

    def _find_one(
        self,
        *conditions: Any,
        include_deleted: bool = False,
    ) -> Optional[T]:
        """Find a single entity matching the given SQLAlchemy conditions."""
        stmt = select(self._model)
        if not include_deleted and hasattr(self._model, "is_deleted"):
            conditions = (self._model.is_deleted == False, *conditions)  # noqa: E712
        stmt = stmt.where(and_(*conditions))
        return self._session.execute(stmt).scalar_one_or_none()

    def _find_many(
        self,
        *conditions: Any,
        include_deleted: bool = False,
        order_by: Optional[Any] = None,
        limit: Optional[int] = None,
    ) -> list[T]:
        """Find multiple entities matching the given conditions."""
        stmt = select(self._model)
        if not include_deleted and hasattr(self._model, "is_deleted"):
            conditions = (self._model.is_deleted == False, *conditions)  # noqa: E712
        stmt = stmt.where(and_(*conditions))
        if order_by is not None:
            stmt = stmt.order_by(order_by)
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(self._session.execute(stmt).scalars().all())
