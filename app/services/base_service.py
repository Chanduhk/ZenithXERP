"""
ZenithX ERP — Base Service

Provides a ``BaseService`` that all concrete services inherit from.
Encapsulates common dependencies (logger, audit) and the Result pattern.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.core.result import Result


class BaseService:
    """Abstract base class for all application services.

    Services encapsulate business logic and return ``Result[T]``
    objects instead of raising exceptions.

    Subclasses should:
        1. Accept repositories and other services via constructor injection.
        2. Use ``self._logger`` for all logging.
        3. Return ``Result.ok(value)`` or ``Result.fail(error)`` from methods.
    """

    def __init__(self, logger_name: Optional[str] = None) -> None:
        name = logger_name or f"app.services.{self.__class__.__name__}"
        self._logger = logging.getLogger(name)

    def _ok(self, value: object = None, **metadata: object) -> Result:
        """Shortcut for ``Result.ok(value)``."""
        return Result.ok(value, metadata=metadata if metadata else None)

    def _fail(
        self,
        error: str,
        error_code: Optional[str] = None,
    ) -> Result:
        """Shortcut for ``Result.fail(error)``."""
        self._logger.warning("Service failure: %s (code=%s)", error, error_code)
        return Result.fail(error, error_code=error_code)

    def _fail_exception(self, exc: Exception) -> Result:
        """Shortcut for ``Result.from_exception(exc)``."""
        self._logger.exception("Service exception: %s", exc)
        return Result.from_exception(exc)
