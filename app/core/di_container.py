"""
ZenithX ERP — Dependency Injection Container

A lightweight, framework-free DI container that supports:
    - **Singleton** lifetime: one instance shared across the application.
    - **Transient** lifetime: a new instance created on every request.
    - **Factory** registration: lazy construction via a callable.
    - **Instance** registration: pre-built objects.

Why not use a DI library?
    Desktop applications have different lifetime semantics from web apps.
    A hand-rolled container is simpler to debug, has zero external
    dependencies, and is perfectly adequate for our use case.

Usage:
    from app.core.di_container import DIContainer

    container = DIContainer()

    # Register a singleton (created once, reused)
    container.register_singleton(DatabaseSession, DatabaseSession, engine=engine)

    # Register a transient (new instance each time)
    container.register_transient(UserRepository, UserRepository)

    # Register a pre-built instance
    container.register_instance(AppSettings, settings)

    # Register a factory
    container.register_factory(AuthService, lambda c: AuthService(c.resolve(UserRepository)))

    # Resolve
    repo = container.resolve(UserRepository)
"""

from __future__ import annotations

import logging
import threading
from enum import Enum, auto
from typing import Any, Callable, Optional, Type, TypeVar

logger = logging.getLogger("app.core.di")

T = TypeVar("T")


class Lifetime(Enum):
    """Defines how long a registered service lives."""

    SINGLETON = auto()
    TRANSIENT = auto()


class _Registration:
    """Internal record for a registered service."""

    __slots__ = (
        "service_type",
        "implementation_type",
        "lifetime",
        "factory",
        "instance",
        "kwargs",
    )

    def __init__(
        self,
        service_type: type,
        implementation_type: Optional[type] = None,
        lifetime: Lifetime = Lifetime.SINGLETON,
        factory: Optional[Callable[..., Any]] = None,
        instance: Optional[Any] = None,
        kwargs: Optional[dict[str, Any]] = None,
    ) -> None:
        self.service_type = service_type
        self.implementation_type = implementation_type
        self.lifetime = lifetime
        self.factory = factory
        self.instance = instance
        self.kwargs = kwargs or {}


class DIContainer:
    """Lightweight dependency injection container.

    Thread-safe. Suitable for desktop application lifetime management.
    """

    def __init__(self) -> None:
        self._registrations: dict[type, _Registration] = {}
        self._singletons: dict[type, Any] = {}
        self._lock = threading.RLock()

    # ── Registration Methods ────────────────────────────────────────────

    def register_singleton(
        self,
        service_type: Type[T],
        implementation_type: Optional[Type[T]] = None,
        **kwargs: Any,
    ) -> None:
        """Register a type as a singleton.

        The first call to ``resolve`` creates the instance; subsequent calls
        return the same object.

        Args:
            service_type: The abstract type or interface to register.
            implementation_type: The concrete class to instantiate.
                Defaults to *service_type* itself.
            **kwargs: Constructor keyword arguments.
        """
        impl = implementation_type or service_type
        with self._lock:
            self._registrations[service_type] = _Registration(
                service_type=service_type,
                implementation_type=impl,
                lifetime=Lifetime.SINGLETON,
                kwargs=kwargs,
            )
        logger.debug(
            "Registered singleton: %s -> %s", service_type.__name__, impl.__name__
        )

    def register_transient(
        self,
        service_type: Type[T],
        implementation_type: Optional[Type[T]] = None,
        **kwargs: Any,
    ) -> None:
        """Register a type as transient (new instance per resolve).

        Args:
            service_type: The abstract type or interface to register.
            implementation_type: The concrete class to instantiate.
            **kwargs: Constructor keyword arguments.
        """
        impl = implementation_type or service_type
        with self._lock:
            self._registrations[service_type] = _Registration(
                service_type=service_type,
                implementation_type=impl,
                lifetime=Lifetime.TRANSIENT,
                kwargs=kwargs,
            )
        logger.debug(
            "Registered transient: %s -> %s", service_type.__name__, impl.__name__
        )

    def register_instance(self, service_type: Type[T], instance: T) -> None:
        """Register a pre-built instance as a singleton.

        Args:
            service_type: The type to register under.
            instance: The object to return on every ``resolve`` call.
        """
        with self._lock:
            self._registrations[service_type] = _Registration(
                service_type=service_type,
                lifetime=Lifetime.SINGLETON,
                instance=instance,
            )
            self._singletons[service_type] = instance
        logger.debug(
            "Registered instance: %s (%s)",
            service_type.__name__,
            type(instance).__name__,
        )

    def register_factory(
        self,
        service_type: Type[T],
        factory: Callable[[DIContainer], T],
        lifetime: Lifetime = Lifetime.SINGLETON,
    ) -> None:
        """Register a factory function for lazy construction.

        The factory receives the container itself, enabling resolution of
        dependencies within the factory.

        Args:
            service_type: The type to register under.
            factory: A callable ``(container) -> instance``.
            lifetime: ``SINGLETON`` (cached) or ``TRANSIENT`` (new each time).
        """
        with self._lock:
            self._registrations[service_type] = _Registration(
                service_type=service_type,
                lifetime=lifetime,
                factory=factory,
            )
        logger.debug("Registered factory: %s (lifetime=%s)", service_type.__name__, lifetime.name)

    # ── Resolution ──────────────────────────────────────────────────────

    def resolve(self, service_type: Type[T]) -> T:
        """Resolve and return an instance for *service_type*.

        Args:
            service_type: The type to resolve.

        Returns:
            An instance of the registered implementation.

        Raises:
            KeyError: If *service_type* has not been registered.
            TypeError: If instantiation fails.
        """
        with self._lock:
            # Check for cached singleton
            if service_type in self._singletons:
                return self._singletons[service_type]

            registration = self._registrations.get(service_type)
            if registration is None:
                raise KeyError(
                    f"Service '{service_type.__name__}' has not been registered "
                    f"in the DI container."
                )

            instance = self._create_instance(registration)

            # Cache singletons
            if registration.lifetime == Lifetime.SINGLETON:
                self._singletons[service_type] = instance

            return instance

    def resolve_optional(self, service_type: Type[T]) -> Optional[T]:
        """Resolve *service_type*, returning ``None`` if not registered."""
        try:
            return self.resolve(service_type)
        except KeyError:
            return None

    # ── Inspection ──────────────────────────────────────────────────────

    def is_registered(self, service_type: type) -> bool:
        """Return ``True`` if *service_type* has been registered."""
        return service_type in self._registrations

    @property
    def registered_types(self) -> list[type]:
        """Return all registered service types."""
        with self._lock:
            return list(self._registrations.keys())

    # ── Lifecycle ───────────────────────────────────────────────────────

    def clear(self) -> None:
        """Remove all registrations and cached singletons.

        Call during application shutdown or test teardown.
        """
        with self._lock:
            self._registrations.clear()
            self._singletons.clear()
        logger.debug("DI container cleared.")

    def reset_singletons(self) -> None:
        """Clear cached singletons without removing registrations.

        Useful for testing — forces fresh instance creation on next resolve.
        """
        with self._lock:
            self._singletons.clear()
        logger.debug("DI singleton cache cleared.")

    # ── Internal ────────────────────────────────────────────────────────

    def _create_instance(self, registration: _Registration) -> Any:
        """Instantiate a service from its registration record."""
        # Pre-built instance
        if registration.instance is not None:
            return registration.instance

        # Factory function
        if registration.factory is not None:
            try:
                return registration.factory(self)
            except Exception as exc:
                raise TypeError(
                    f"Factory for '{registration.service_type.__name__}' raised: {exc}"
                ) from exc

        # Constructor-based creation
        if registration.implementation_type is not None:
            try:
                return registration.implementation_type(**registration.kwargs)
            except Exception as exc:
                raise TypeError(
                    f"Failed to instantiate '{registration.implementation_type.__name__}': {exc}"
                ) from exc

        raise TypeError(
            f"Registration for '{registration.service_type.__name__}' has no "
            f"implementation, factory, or instance."
        )
