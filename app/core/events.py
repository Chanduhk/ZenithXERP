"""
ZenithX ERP — Domain Event Bus

An in-process publish/subscribe event bus for decoupled communication
between application modules. Events are dispatched synchronously by
default, with an option for Qt-signal-based async dispatch.

Design:
    - Handlers are plain callables ``(event_data: dict) -> None``.
    - Event names follow dot-notation: ``"user.login"``, ``"company.create"``.
    - Wildcard subscriptions are supported: ``"user.*"`` listens to all
      events in the ``user`` namespace.
    - Thread-safe via a reentrant lock.

Usage:
    from app.core.events import EventBus, DomainEvent

    # Subscribe
    EventBus.subscribe("user.login", on_user_login)
    EventBus.subscribe("user.*", on_any_user_event)

    # Publish
    EventBus.publish("user.login", {"user_id": 42, "ip": "127.0.0.1"})

    # Publish with DomainEvent
    event = DomainEvent(name="company.create", data={"company_id": 1})
    EventBus.publish_event(event)
"""

from __future__ import annotations

import fnmatch
import logging
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional
from uuid import uuid4

logger = logging.getLogger("app.events")

# Type alias for event handler callables.
EventHandler = Callable[[dict[str, Any]], None]


@dataclass(frozen=True)
class DomainEvent:
    """Represents a domain event that can be published on the event bus.

    Attributes:
        name: Dot-notation event name (e.g. ``"user.login"``).
        data: Arbitrary event payload.
        event_id: Unique identifier for this event instance.
        timestamp: Unix timestamp when the event was created.
        source: Optional identifier of the component that raised the event.
    """

    name: str
    data: dict[str, Any] = field(default_factory=dict)
    event_id: str = field(default_factory=lambda: uuid4().hex)
    timestamp: float = field(default_factory=time.time)
    source: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a dictionary for logging or persistence."""
        return {
            "event_id": self.event_id,
            "name": self.name,
            "data": self.data,
            "timestamp": self.timestamp,
            "source": self.source,
        }


class _EventBus:
    """Singleton event bus implementation.

    Access via the module-level ``EventBus`` instance — do NOT instantiate
    this class directly.
    """

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = {}
        self._lock = threading.RLock()

    # ── Subscription Management ─────────────────────────────────────────

    def subscribe(self, event_name: str, handler: EventHandler) -> None:
        """Register *handler* to be called when *event_name* is published.

        Args:
            event_name: Exact event name or glob pattern (e.g. ``"user.*"``).
            handler: Callable accepting a single ``dict`` argument.
        """
        with self._lock:
            if event_name not in self._handlers:
                self._handlers[event_name] = []
            if handler not in self._handlers[event_name]:
                self._handlers[event_name].append(handler)
                logger.debug(
                    "Subscribed handler %s to event '%s'.",
                    handler.__qualname__,
                    event_name,
                )

    def unsubscribe(self, event_name: str, handler: EventHandler) -> None:
        """Remove *handler* from the subscription list for *event_name*."""
        with self._lock:
            handlers = self._handlers.get(event_name, [])
            if handler in handlers:
                handlers.remove(handler)
                logger.debug(
                    "Unsubscribed handler %s from event '%s'.",
                    handler.__qualname__,
                    event_name,
                )

    def unsubscribe_all(self, event_name: Optional[str] = None) -> None:
        """Remove all handlers for *event_name*, or all handlers if ``None``."""
        with self._lock:
            if event_name:
                self._handlers.pop(event_name, None)
            else:
                self._handlers.clear()

    # ── Publishing ──────────────────────────────────────────────────────

    def publish(self, event_name: str, data: Optional[dict[str, Any]] = None) -> None:
        """Publish an event, invoking all matching handlers synchronously.

        Handlers are invoked in subscription order. If a handler raises an
        exception, it is logged and the remaining handlers still execute.

        Args:
            event_name: The event to publish (e.g. ``"user.login"``).
            data: Event payload passed to each handler.
        """
        event_data = data or {}
        handlers = self._get_matching_handlers(event_name)

        for handler in handlers:
            try:
                handler(event_data)
            except Exception:
                logger.exception(
                    "Error in event handler %s for event '%s'.",
                    handler.__qualname__,
                    event_name,
                )

    def publish_event(self, event: DomainEvent) -> None:
        """Publish a ``DomainEvent`` object."""
        payload = event.data.copy()
        payload["__event_id__"] = event.event_id
        payload["__timestamp__"] = event.timestamp
        payload["__source__"] = event.source
        self.publish(event.name, payload)

    # ── Introspection ───────────────────────────────────────────────────

    def has_subscribers(self, event_name: str) -> bool:
        """Return ``True`` if at least one handler is registered for *event_name*."""
        return len(self._get_matching_handlers(event_name)) > 0

    def subscriber_count(self, event_name: str) -> int:
        """Return the number of handlers registered for *event_name*."""
        return len(self._get_matching_handlers(event_name))

    @property
    def registered_events(self) -> list[str]:
        """Return a list of all event names with active subscriptions."""
        with self._lock:
            return [name for name, handlers in self._handlers.items() if handlers]

    # ── Internal ────────────────────────────────────────────────────────

    def _get_matching_handlers(self, event_name: str) -> list[EventHandler]:
        """Collect all handlers whose subscription pattern matches *event_name*."""
        matched: list[EventHandler] = []
        with self._lock:
            for pattern, handlers in self._handlers.items():
                if pattern == event_name or fnmatch.fnmatch(event_name, pattern):
                    matched.extend(handlers)
        return matched


# Module-level singleton — the only instance the application should use.
EventBus = _EventBus()
