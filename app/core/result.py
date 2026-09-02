"""
ZenithX ERP — Result Pattern

A monadic ``Result[T]`` type for explicit, exception-free error propagation
in the service layer. Services return ``Result`` objects instead of raising
exceptions, enabling callers to handle success and failure uniformly.

Usage:
    from app.core.result import Result

    # In a service:
    def create_user(self, data) -> Result[User]:
        if not data.email:
            return Result.fail("Email is required", error_code="VAL_001")
        user = self._repo.create(User(**data))
        return Result.ok(user)

    # In a controller:
    result = service.create_user(data)
    if result.is_success:
        show_success(result.value)
    else:
        show_error(result.error)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Generic, Optional, TypeVar

T = TypeVar("T")
U = TypeVar("U")


@dataclass(frozen=True)
class Result(Generic[T]):
    """Encapsulates either a success value or an error.

    This is a *value object* — once created it cannot be mutated.

    Attributes:
        success: ``True`` when the operation succeeded.
        _value: The payload on success (access via ``.value``).
        error: Human-readable error message on failure.
        error_code: Machine-readable error code on failure.
        errors: List of granular error messages (e.g. field-level validation).
        metadata: Arbitrary key-value data (pagination info, warnings, etc.).
    """

    success: bool
    _value: Optional[T] = field(default=None, repr=False)
    error: Optional[str] = None
    error_code: Optional[str] = None
    errors: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    # ── Constructors ────────────────────────────────────────────────────

    @classmethod
    def ok(
        cls,
        value: T,
        *,
        metadata: Optional[dict[str, Any]] = None,
    ) -> Result[T]:
        """Create a successful result wrapping *value*."""
        return cls(
            success=True,
            _value=value,
            metadata=metadata or {},
        )

    @classmethod
    def fail(
        cls,
        error: str,
        *,
        error_code: Optional[str] = None,
        errors: Optional[list[str]] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> Result[T]:
        """Create a failure result with an error message."""
        return cls(
            success=False,
            error=error,
            error_code=error_code,
            errors=tuple(errors) if errors else (),
            metadata=metadata or {},
        )

    @classmethod
    def from_exception(
        cls,
        exception: Exception,
        *,
        error_code: Optional[str] = None,
    ) -> Result[T]:
        """Create a failure result from a caught exception."""
        return cls.fail(
            error=str(exception),
            error_code=error_code or getattr(exception, "error_code", None),
        )

    # ── Properties ──────────────────────────────────────────────────────

    @property
    def is_success(self) -> bool:
        """Return ``True`` if the operation succeeded."""
        return self.success

    @property
    def is_failure(self) -> bool:
        """Return ``True`` if the operation failed."""
        return not self.success

    @property
    def value(self) -> T:
        """Return the wrapped value.

        Raises:
            ValueError: If accessed on a failure result.
        """
        if not self.success:
            raise ValueError(
                f"Cannot access value of a failed Result. Error: {self.error}"
            )
        return self._value  # type: ignore[return-value]

    @property
    def value_or_none(self) -> Optional[T]:
        """Return the wrapped value, or ``None`` on failure."""
        return self._value if self.success else None

    # ── Functional Combinators ──────────────────────────────────────────

    def map(self, func: Callable[[T], U]) -> Result[U]:
        """Apply *func* to the value if successful, propagate failure otherwise."""
        if self.success:
            try:
                return Result.ok(func(self._value), metadata=self.metadata)  # type: ignore[arg-type]
            except Exception as exc:
                return Result.from_exception(exc)
        return Result.fail(
            error=self.error or "Unknown error",
            error_code=self.error_code,
            errors=list(self.errors),
            metadata=self.metadata,
        )

    def flat_map(self, func: Callable[[T], Result[U]]) -> Result[U]:
        """Apply *func* (which returns a Result) to the value if successful."""
        if self.success:
            try:
                return func(self._value)  # type: ignore[arg-type]
            except Exception as exc:
                return Result.from_exception(exc)
        return Result.fail(
            error=self.error or "Unknown error",
            error_code=self.error_code,
            errors=list(self.errors),
            metadata=self.metadata,
        )

    def on_success(self, func: Callable[[T], None]) -> Result[T]:
        """Execute *func* as a side effect on success, returning self."""
        if self.success:
            func(self._value)  # type: ignore[arg-type]
        return self

    def on_failure(self, func: Callable[[str], None]) -> Result[T]:
        """Execute *func* with the error message on failure, returning self."""
        if not self.success:
            func(self.error or "Unknown error")
        return self

    def value_or(self, default: T) -> T:
        """Return the value on success, or *default* on failure."""
        return self._value if self.success else default  # type: ignore[return-value]

    # ── Serialization ───────────────────────────────────────────────────

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a dictionary (useful for logging and debugging)."""
        data: dict[str, Any] = {"success": self.success}
        if self.success:
            data["value"] = repr(self._value)
        else:
            data["error"] = self.error
            if self.error_code:
                data["error_code"] = self.error_code
            if self.errors:
                data["errors"] = list(self.errors)
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def __bool__(self) -> bool:
        """Allow ``if result:`` as shorthand for ``if result.is_success:``."""
        return self.success


class PaginatedResult(Generic[T]):
    """Wraps a list of items with pagination metadata.

    Used by repository ``get_all`` methods and passed through services
    as ``Result[PaginatedResult[T]]``.

    Attributes:
        items: The current page of results.
        total: Total number of records matching the query.
        page: Current page number (1-indexed).
        per_page: Number of items per page.
        total_pages: Computed total number of pages.
    """

    __slots__ = ("items", "total", "page", "per_page")

    def __init__(
        self,
        items: list[T],
        total: int,
        page: int = 1,
        per_page: int = 25,
    ) -> None:
        self.items = items
        self.total = total
        self.page = page
        self.per_page = per_page

    @property
    def total_pages(self) -> int:
        """Total number of pages."""
        if self.per_page <= 0:
            return 0
        return max(1, (self.total + self.per_page - 1) // self.per_page)

    @property
    def has_next(self) -> bool:
        """True if there is a next page."""
        return self.page < self.total_pages

    @property
    def has_previous(self) -> bool:
        """True if there is a previous page."""
        return self.page > 1

    @property
    def is_empty(self) -> bool:
        """True if the result set is empty."""
        return len(self.items) == 0

    def to_dict(self) -> dict[str, Any]:
        """Serialize pagination metadata."""
        return {
            "items_count": len(self.items),
            "total": self.total,
            "page": self.page,
            "per_page": self.per_page,
            "total_pages": self.total_pages,
            "has_next": self.has_next,
            "has_previous": self.has_previous,
        }
