"""
SQLiteSchemaMigrator — Embedded Desktop SQLite Schema Migration Mechanism.

Official embedded desktop SQLite schema migration mechanism for ZenithX ERP.
SQLite does not alter existing tables when SQLAlchemy metadata changes.
This migrator keeps user databases compatible with the current ORM across
application updates by creating missing tables, adding missing columns, and
creating indexes without dropping, replacing, or recreating existing data.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import Engine, inspect, text
from sqlalchemy.schema import Index
from sqlalchemy.sql.schema import Column

from app.database.base_entity import BaseEntity

logger = logging.getLogger("app.database")


class SQLiteSchemaMigrator:
    """Embedded desktop SQLite schema migration mechanism for ZenithX ERP.

    Provides idempotent, additive migration for SQLAlchemy metadata on SQLite.
    Protects user data across updates while synchronizing table and column definitions.
    """

    def __init__(self, engine: Engine):
        self._engine = engine
        self._dialect = engine.dialect

    def migrate(self) -> None:
        if self._dialect.name != "sqlite":
            BaseEntity.metadata.create_all(bind=self._engine)
            return

        with self._engine.begin() as connection:
            connection.execute(text("PRAGMA foreign_keys = OFF"))
            try:
                self._create_missing_tables(connection)
                self._add_missing_columns(connection)
                self._create_missing_indexes(connection)
            finally:
                connection.execute(text("PRAGMA foreign_keys = ON"))

    def _create_missing_tables(self, connection) -> None:
        inspector = inspect(connection)
        existing_tables = set(inspector.get_table_names())
        for table in BaseEntity.metadata.sorted_tables:
            if table.name not in existing_tables:
                logger.info("Creating missing SQLite table: %s", table.name)
                table.create(bind=connection, checkfirst=True)

    def _add_missing_columns(self, connection) -> None:
        inspector = inspect(connection)
        existing_tables = set(inspector.get_table_names())
        for table in BaseEntity.metadata.sorted_tables:
            if table.name not in existing_tables:
                continue
            existing_columns = {column["name"] for column in inspector.get_columns(table.name)}
            for column in table.columns:
                if column.name in existing_columns:
                    continue
                definition = self._column_definition(column)
                logger.info("Adding missing SQLite column: %s.%s", table.name, column.name)
                connection.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN {definition}'))

    def _create_missing_indexes(self, connection) -> None:
        inspector = inspect(connection)
        existing_tables = set(inspector.get_table_names())
        for table in BaseEntity.metadata.sorted_tables:
            if table.name not in existing_tables:
                continue
            for index in self._indexes_for_table(table):
                try:
                    index.create(bind=connection, checkfirst=True)
                except Exception:
                    logger.exception(
                        "Could not create SQLite index %s on %s. Existing data was left untouched.",
                        index.name,
                        table.name,
                    )

    def _indexes_for_table(self, table) -> list[Index]:
        indexes = list(table.indexes)
        for column in table.columns:
            if column.index:
                name = f"ix_{table.name}_{column.name}"
                if not any(index.name == name for index in indexes):
                    indexes.append(Index(name, column))
        return indexes

    def _column_definition(self, column: Column[Any]) -> str:
        name = self._dialect.identifier_preparer.quote(column.name)
        type_sql = column.type.compile(dialect=self._dialect)
        parts = [name, type_sql]

        default_sql = self._default_sql(column)
        if default_sql is not None:
            parts.append(f"DEFAULT {default_sql}")

        if column.primary_key:
            parts.append("PRIMARY KEY")
        elif not column.nullable and default_sql is not None:
            parts.append("NOT NULL")

        return " ".join(parts)

    def _default_sql(self, column: Column[Any]) -> str | None:
        if column.server_default is not None:
            compiled = column.server_default.arg.compile(dialect=self._dialect) if hasattr(column.server_default.arg, "compile") else str(column.server_default.arg)
            compiled_text = str(compiled).strip()
            if "CURRENT_" in compiled_text.upper() or "(" in compiled_text:
                return self._fallback_default(column)
            return compiled_text

        default = column.default
        if default is None or default.is_callable:
            return self._fallback_default(column)
        return self._literal_default(default.arg)

    def _fallback_default(self, column: Column[Any]) -> str | None:
        if column.nullable or column.primary_key:
            return None

        python_type = None
        try:
            python_type = column.type.python_type
        except NotImplementedError:
            pass

        if python_type is bool:
            return "0"
        if python_type in (int, float):
            return "0"
        if python_type is str:
            return "''"
        return "''"

    def _literal_default(self, value: Any) -> str:
        if hasattr(value, "value"):
            value = value.name
        if isinstance(value, bool):
            return "1" if value else "0"
        if isinstance(value, (int, float)):
            return str(value)
        escaped = str(value).replace("'", "''")
        return f"'{escaped}'"
