"""
Automated V1 -> V2 SQLite Schema Migration and Data Integrity Test.

Verifies:
1. Existing database with V1 schema and representative data is upgraded cleanly.
2. Existing records remain intact without data loss.
3. New columns and tables added in current schema exist after migration.
4. New records using the updated schema can be inserted and queried.
"""

import sqlite3
import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session

from app.database.sqlite_migrator import SQLiteSchemaMigrator
from app.database.base_entity import BaseEntity
from app.models.company import Company
from app.models.customer import Customer
from app.models.user import User


def test_v1_to_v2_migration(tmp_path):
    db_path = tmp_path / "zenithx_v1_test.db"

    # Step 1: Create a V1 database with a partial/legacy schema
    with sqlite3.connect(str(db_path)) as conn:
        cursor = conn.cursor()
        
        # Legacy companies table
        cursor.execute("""
            CREATE TABLE companies (
                id VARCHAR(36) PRIMARY KEY,
                created_at TIMESTAMP,
                updated_at TIMESTAMP,
                is_deleted BOOLEAN DEFAULT 0,
                version INTEGER DEFAULT 1,
                name VARCHAR(255) NOT NULL,
                legal_name VARCHAR(255),
                email VARCHAR(255)
            )
        """)
        
        # Legacy customers table (missing some newer columns like alternate_mobile, pan, etc.)
        cursor.execute("""
            CREATE TABLE customers (
                id VARCHAR(36) PRIMARY KEY,
                created_at TIMESTAMP,
                updated_at TIMESTAMP,
                is_deleted BOOLEAN DEFAULT 0,
                version INTEGER DEFAULT 1,
                company_id VARCHAR(36) NOT NULL,
                name VARCHAR(255) NOT NULL,
                email VARCHAR(255),
                phone VARCHAR(20)
            )
        """)
        
        # Insert representative V1 data
        cursor.execute("""
            INSERT INTO companies (id, name, legal_name, email, is_deleted, version)
            VALUES ('comp-1', 'Acme Corp', 'Acme Corporation Ltd', 'info@acme.com', 0, 1)
        """)
        cursor.execute("""
            INSERT INTO customers (id, company_id, name, email, phone, is_deleted, version)
            VALUES ('cust-1', 'comp-1', 'John Doe', 'john@example.com', '9876543210', 0, 1)
        """)
        conn.commit()

    # Verify initial V1 state
    with sqlite3.connect(str(db_path)) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in cursor.fetchall()}
        assert "companies" in tables
        assert "customers" in tables
        assert "invoices" not in tables
        assert "quotations" not in tables

    # Step 2: Run SQLiteSchemaMigrator on this existing V1 database
    engine = create_engine(f"sqlite:///{db_path}")
    migrator = SQLiteSchemaMigrator(engine)
    migrator.migrate()

    # Step 3: Confirm old records remain intact
    with Session(engine) as session:
        comp = session.query(Company).filter_by(id="comp-1").first()
        assert comp is not None
        assert comp.name == "Acme Corp"
        assert comp.legal_name == "Acme Corporation Ltd"
        assert comp.email == "info@acme.com"

        cust = session.query(Customer).filter_by(id="cust-1").first()
        assert cust is not None
        assert cust.name == "John Doe"
        assert cust.email == "john@example.com"
        assert cust.phone == "9876543210"

    # Step 4: Confirm new schema exists (tables and columns)
    inspector = inspect(engine)
    current_tables = set(inspector.get_table_names())
    assert "invoices" in current_tables
    assert "quotations" in current_tables
    assert "products" in current_tables
    assert "users" in current_tables

    customer_cols = {col["name"] for col in inspector.get_columns("customers")}
    assert "alternate_mobile" in customer_cols
    assert "pan" in customer_cols
    assert "customer_type" in customer_cols

    # Step 5: Confirm new records can be created using the new schema
    with Session(engine) as session:
        new_customer = Customer(
            id="cust-2",
            company_id="comp-1",
            name="Jane Smith",
            email="jane@example.com",
            customer_type="business",
            pan="ABCDE1234F",
            alternate_mobile="9123456780",
        )
        session.add(new_customer)
        session.commit()

    with Session(engine) as session:
        fetched = session.query(Customer).filter_by(id="cust-2").first()
        assert fetched is not None
        assert fetched.pan == "ABCDE1234F"
        assert fetched.alternate_mobile == "9123456780"

    engine.dispose()
