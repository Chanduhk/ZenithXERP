"""
Tests for per-company invoice sequence isolation.
Ensures that invoice number sequences are strictly scoped to the company_id.
"""

from __future__ import annotations

import pytest
from datetime import date
from sqlalchemy.orm import Session

from app.models.company import Company
from app.models.customer import Customer
from app.models.invoice import Invoice, InvoiceType, InvoiceStatus
from app.repositories.invoice_repository import InvoiceRepository


@pytest.fixture
def invoice_repo(db_session):
    return InvoiceRepository(db_session.get_scoped_session())


def create_test_company(session: Session, name: str) -> Company:
    company = Company(
        name=name,
        email=f"{name.lower().replace(' ', '')}@test.com",
        phone="1234567890",
        address_line1="123 Test St",
        city="Test City",
        state="Test State",
        country="Test Country",
        pincode="12345",
        industry="Technology",
        currency="USD"
    )
    session.add(company)
    session.commit()
    return company


def create_test_customer(session: Session, company_id: str, name: str) -> Customer:
    customer = Customer(
        company_id=company_id,
        name=name,
        email=f"{name.lower().replace(' ', '')}@test.com",
        phone="1234567890",
        billing_address_line1="123 Test St",
        shipping_address_line1="123 Test St",
        gstin="TAX123",
        credit_limit=1000.0
    )
    session.add(customer)
    session.commit()
    return customer


def test_first_invoice_starts_at_one(db_session, invoice_repo):
    session = db_session.get_scoped_session()
    company = create_test_company(session, "Company A")
    
    seq = invoice_repo.get_next_sequence(company.id, "INV/2026-27")
    assert seq == 1


def test_second_invoice_increments(db_session, invoice_repo):
    session = db_session.get_scoped_session()
    company = create_test_company(session, "Company A")
    customer = create_test_customer(session, company.id, "Customer A")
    
    invoice = Invoice(
        company_id=company.id,
        invoice_number="INV/2026-27/001",
        invoice_date=date.today(),
        customer_id=customer.id
    )
    session.add(invoice)
    session.commit()
    
    seq = invoice_repo.get_next_sequence(company.id, "INV/2026-27")
    assert seq == 2


def test_independent_company_sequences(db_session, invoice_repo):
    session = db_session.get_scoped_session()
    company_a = create_test_company(session, "Company A")
    company_b = create_test_company(session, "Company B")
    customer_a = create_test_customer(session, company_a.id, "Customer A")
    
    # Company A has 3 invoices
    for i in range(1, 4):
        invoice = Invoice(
            company_id=company_a.id,
            invoice_number=f"INV/2026-27/{i:03d}",
            invoice_date=date.today(),
            customer_id=customer_a.id
        )
        session.add(invoice)
    session.commit()
    
    # Company A next should be 4
    seq_a = invoice_repo.get_next_sequence(company_a.id, "INV/2026-27")
    assert seq_a == 4
    
    # Company B next should be 1, completely unaffected by Company A
    seq_b = invoice_repo.get_next_sequence(company_b.id, "INV/2026-27")
    assert seq_b == 1


def test_different_prefixes_are_independent(db_session, invoice_repo):
    session = db_session.get_scoped_session()
    company = create_test_company(session, "Company A")
    customer = create_test_customer(session, company.id, "Customer A")
    
    invoice = Invoice(
        company_id=company.id,
        invoice_number="INV/2025-26/099",
        invoice_date=date.today(),
        customer_id=customer.id
    )
    session.add(invoice)
    session.commit()
    
    # Next for 2026-27 should be 1
    seq = invoice_repo.get_next_sequence(company.id, "INV/2026-27")
    assert seq == 1


def test_handles_non_integer_suffixes_safely(db_session, invoice_repo):
    session = db_session.get_scoped_session()
    company = create_test_company(session, "Company A")
    customer = create_test_customer(session, company.id, "Customer A")
    
    invoice = Invoice(
        company_id=company.id,
        invoice_number="INV/2026-27/XYZ",
        invoice_date=date.today(),
        customer_id=customer.id
    )
    session.add(invoice)
    session.commit()
    
    seq = invoice_repo.get_next_sequence(company.id, "INV/2026-27")
    assert seq == 1


def test_handles_large_gaps_in_sequence(db_session, invoice_repo):
    session = db_session.get_scoped_session()
    company = create_test_company(session, "Company A")
    customer = create_test_customer(session, company.id, "Customer A")
    
    invoice = Invoice(
        company_id=company.id,
        invoice_number="INV/2026-27/050",
        invoice_date=date.today(),
        customer_id=customer.id
    )
    session.add(invoice)
    session.commit()
    
    seq = invoice_repo.get_next_sequence(company.id, "INV/2026-27")
    assert seq == 51


def test_different_companies_can_have_same_invoice_number(db_session, invoice_repo):
    session = db_session.get_scoped_session()
    company_a = create_test_company(session, "Company A")
    company_b = create_test_company(session, "Company B")
    customer_a = create_test_customer(session, company_a.id, "Customer A")
    customer_b = create_test_customer(session, company_b.id, "Customer B")
    
    inv_a = Invoice(
        company_id=company_a.id,
        invoice_number="INV/2026-27/001",
        invoice_date=date.today(),
        customer_id=customer_a.id
    )
    inv_b = Invoice(
        company_id=company_b.id,
        invoice_number="INV/2026-27/001",
        invoice_date=date.today(),
        customer_id=customer_b.id
    )
    session.add_all([inv_a, inv_b])
    
    # Should not raise IntegrityError
    session.commit()
    
    assert invoice_repo.get_next_sequence(company_a.id, "INV/2026-27") == 2
    assert invoice_repo.get_next_sequence(company_b.id, "INV/2026-27") == 2


def test_multiple_companies_concurrent_sequence(db_session, invoice_repo):
    session = db_session.get_scoped_session()
    company_a = create_test_company(session, "Company A")
    company_b = create_test_company(session, "Company B")
    company_c = create_test_company(session, "Company C")
    customer_a = create_test_customer(session, company_a.id, "Customer A")
    customer_b = create_test_customer(session, company_b.id, "Customer B")
    customer_c = create_test_customer(session, company_c.id, "Customer C")
    
    session.add(Invoice(company_id=company_a.id, invoice_number="INV/2026-27/010", invoice_date=date.today(), customer_id=customer_a.id))
    session.add(Invoice(company_id=company_b.id, invoice_number="INV/2026-27/005", invoice_date=date.today(), customer_id=customer_b.id))
    session.add(Invoice(company_id=company_c.id, invoice_number="INV/2026-27/020", invoice_date=date.today(), customer_id=customer_c.id))
    session.commit()
    
    assert invoice_repo.get_next_sequence(company_a.id, "INV/2026-27") == 11
    assert invoice_repo.get_next_sequence(company_b.id, "INV/2026-27") == 6
    assert invoice_repo.get_next_sequence(company_c.id, "INV/2026-27") == 21


def test_deleted_invoices_are_considered(db_session, invoice_repo):
    session = db_session.get_scoped_session()
    company = create_test_company(session, "Company A")
    customer = create_test_customer(session, company.id, "Customer A")
    
    invoice = Invoice(
        company_id=company.id,
        invoice_number="INV/2026-27/005",
        invoice_date=date.today(),
        customer_id=customer.id,
        is_deleted=True
    )
    session.add(invoice)
    session.commit()
    
    # Sequence should STILL increment past deleted invoices to prevent reusing numbers
    # But wait, our current logic uses select().where() without filtering is_deleted!
    # Let's verify that's the intended behavior (it usually is for audit purposes).
    seq = invoice_repo.get_next_sequence(company.id, "INV/2026-27")
    assert seq == 6


def test_sequence_generator_ignores_unrelated_invoice_types(db_session, invoice_repo):
    session = db_session.get_scoped_session()
    company = create_test_company(session, "Company A")
    customer = create_test_customer(session, company.id, "Customer A")
    
    invoice = Invoice(
        company_id=company.id,
        invoice_number="PROFORMA/2026-27/050",
        invoice_date=date.today(),
        customer_id=customer.id,
        invoice_type=InvoiceType.PROFORMA
    )
    session.add(invoice)
    session.commit()
    
    seq = invoice_repo.get_next_sequence(company.id, "INV/2026-27")
    assert seq == 1
