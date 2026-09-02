"""
ZenithX ERP — SQLAlchemy Engine Factory

Creates and configures the SQLAlchemy ``Engine`` with optimal settings
for both SQLite (Phase 1) and future PostgreSQL.

SQLite-specific optimizations:
    - WAL journal mode for concurrent reads.
    - Foreign key enforcement.
    - Synchronous = NORMAL for balanced durability/speed.

Usage:
    from app.database.engine import create_engine_factory

    engine = create_engine_factory(database_url, echo=False)
"""

from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy import Engine, event, text
from sqlalchemy import create_engine as sa_create_engine

logger = logging.getLogger("app.database")


def create_engine_factory(
    database_url: str,
    echo: bool = False,
    pool_size: int = 5,
    max_overflow: int = 10,
    pool_timeout: int = 30,
    pool_recycle: int = 3600,
) -> Engine:
    """Create a configured SQLAlchemy ``Engine``.

    Args:
        database_url: SQLAlchemy connection URL
            (e.g. ``"sqlite:///path/to/db.sqlite"``).
        echo: If ``True``, echo all SQL to the logger.
        pool_size: Connection pool size (ignored for SQLite).
        max_overflow: Max overflow connections beyond pool_size.
        pool_timeout: Seconds to wait for a pool connection.
        pool_recycle: Seconds before a connection is recycled.

    Returns:
        A configured ``sqlalchemy.Engine``.
    """
    is_sqlite = database_url.startswith("sqlite")

    if is_sqlite:
        # SQLite doesn't support connection pooling in the traditional sense.
        # Use StaticPool for single-threaded or NullPool for multi-threaded.
        from sqlalchemy.pool import StaticPool
        
        connect_args = {"check_same_thread": False}
        kwargs = {
            "echo": echo,
            "connect_args": connect_args,
            "pool_pre_ping": True,
        }
        if ":memory:" in database_url:
            kwargs["poolclass"] = StaticPool
            
        engine = sa_create_engine(
            database_url,
            **kwargs
        )
        _configure_sqlite(engine)
    else:
        # PostgreSQL or other server databases
        engine = sa_create_engine(
            database_url,
            echo=echo,
            pool_size=pool_size,
            max_overflow=max_overflow,
            pool_timeout=pool_timeout,
            pool_recycle=pool_recycle,
            pool_pre_ping=True,
        )

    logger.info(
        "Database engine created: driver=%s, echo=%s",
        "sqlite" if is_sqlite else "postgresql",
        echo,
    )

    return engine


def _configure_sqlite(engine: Engine) -> None:
    """Apply SQLite-specific optimizations via connection events.

    These PRAGMA statements are executed on every new connection to ensure
    they take effect (SQLite PRAGMAs are per-connection, not per-database).
    """

    @event.listens_for(engine, "connect")
    def _on_connect(
        dbapi_connection: object, connection_record: object
    ) -> None:
        cursor = dbapi_connection.cursor()  # type: ignore[union-attr]

        # Enable foreign key enforcement (disabled by default in SQLite)
        cursor.execute("PRAGMA foreign_keys = ON")

        # WAL mode: allows concurrent readers + one writer
        cursor.execute("PRAGMA journal_mode = WAL")

        # NORMAL synchronous: good balance of durability and speed
        cursor.execute("PRAGMA synchronous = NORMAL")

        # Increase cache size to 64 MB (negative = KB)
        cursor.execute("PRAGMA cache_size = -65536")

        # Temp store in memory for better performance
        cursor.execute("PRAGMA temp_store = MEMORY")

        # Memory-mapped I/O size (256 MB)
        cursor.execute("PRAGMA mmap_size = 268435456")

        # Enable busy timeout (5 seconds) to avoid SQLITE_BUSY errors
        cursor.execute("PRAGMA busy_timeout = 5000")

        cursor.close()

    logger.debug("SQLite pragmas configured (WAL, FK enforcement, cache).")


def verify_connection(engine: Engine) -> bool:
    """Test the database connection by executing a simple query.

    Args:
        engine: The SQLAlchemy engine to test.

    Returns:
        ``True`` if the connection is healthy, ``False`` otherwise.
    """
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Database connection verified successfully.")
        return True
    except Exception:
        logger.exception("Database connection verification failed.")
        return False
