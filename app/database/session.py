"""
ZenithX ERP — Database Session Management

Provides a ``DatabaseSession`` class that manages SQLAlchemy sessions
with context-manager support, auto-commit/rollback, and thread safety.

Usage:
    db = DatabaseSession(engine)

    # Context manager (recommended)
    with db.session() as session:
        user = session.query(User).get(1)
        user.name = "Updated"
        # Auto-commits on exit, auto-rollbacks on exception.

    # Scoped session for background threads
    session = db.get_scoped_session()
    try:
        ...
        session.commit()
    finally:
        session.remove()
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import Engine
from sqlalchemy.orm import Session, scoped_session, sessionmaker, close_all_sessions

logger = logging.getLogger("app.database")


class DatabaseSession:
    """Manages SQLAlchemy session lifecycle.

    Attributes:
        engine: The SQLAlchemy engine this session factory is bound to.
    """

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self._session_factory = sessionmaker(
            bind=engine,
            autocommit=False,
            autoflush=True,
            expire_on_commit=False,
        )
        self._scoped_factory = scoped_session(self._session_factory)
        logger.debug("DatabaseSession initialized.")

    @contextmanager
    def session(self) -> Generator[Session, None, None]:
        """Provide a transactional session scope.

        - Commits on successful exit.
        - Rolls back on exception.
        - Always closes the session.

        Yields:
            A ``Session`` instance bound to the current engine.
        """
        session = self._session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            logger.exception("Session rolled back due to exception.")
            raise
        finally:
            session.close()

    def get_scoped_session(self) -> scoped_session:
        """Return a thread-local scoped session.

        Use this for background threads that need their own session.
        Always call ``session.remove()`` when done.

        Returns:
            A ``scoped_session`` proxy.
        """
        return self._scoped_factory

    def create_session(self) -> Session:
        """Create a new standalone session.

        The caller is responsible for committing, rolling back, and
        closing this session.

        Returns:
            A new ``Session`` instance.
        """
        return self._session_factory()

    def close_all(self) -> None:
        """Close all sessions and dispose of the engine's connection pool.

        Call during application shutdown.
        """
        try:
            close_all_sessions()
        except Exception as exc:
            logger.warning("Error during close_all_sessions: %s", exc)
        self._scoped_factory.remove()
        self.engine.dispose()
        logger.info("All database sessions closed and engine disposed.")

    def remove_scoped_session(self) -> None:
        """Release the current thread's scoped session back to the pool."""
        self._scoped_factory.remove()
