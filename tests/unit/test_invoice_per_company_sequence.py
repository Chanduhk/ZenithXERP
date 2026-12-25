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


def test_format_document_number_all_five_formats():
    from app.utils.document_number import format_document_number, DocumentNumberFormat
    test_date = date(2026, 11, 11)

    # Format 1: PREFIX/0001/26-27
    f1 = format_document_number("INVO", 1, DocumentNumberFormat.PREFIX_SEQ_FY_SHORT.value, doc_date=test_date)
    assert f1 == "INVO/0001/26-27"

    # Format 2: PREFIX/26-27/0001
    f2 = format_document_number("INVO", 1, DocumentNumberFormat.PREFIX_FY_SHORT_SEQ.value, doc_date=test_date)
    assert f2 == "INVO/26-27/0001"

    # Format 3: PREFIX-0001-26-27
    f3 = format_document_number("INVO", 1, DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_HYPHEN.value, doc_date=test_date)
    assert f3 == "INVO-0001-26-27"

    # Format 4: PREFIX_0001_26-27
    f4 = format_document_number("INVO", 1, DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_UNDERSCORE.value, doc_date=test_date)
    assert f4 == "INVO_0001_26-27"

    # Format 5: PREFIX/2026-27/0001
    f5 = format_document_number("INVO", 1, DocumentNumberFormat.PREFIX_FY_FULL_SEQ.value, doc_date=test_date)
    assert f5 == "INVO/2026-27/0001"


def test_sequence_continuity_across_all_five_formats(db_session, invoice_repo):
    """Verify sequence continues seamlessly when switching between all 5 formats."""
    session = db_session.get_scoped_session()
    company = create_test_company(session, "MultiFormat Co")
    customer = create_test_customer(session, company.id, "Customer MF")

    # Document 1 created with Format 1: INVO/0001/26-27
    session.add(Invoice(company_id=company.id, invoice_number="INVO/0001/26-27", invoice_date=date.today(), customer_id=customer.id))
    session.commit()
    assert invoice_repo.get_next_sequence(company.id, "INVO") == 2

    # Document 2 created with Format 3: INVO-0002-26-27
    session.add(Invoice(company_id=company.id, invoice_number="INVO-0002-26-27", invoice_date=date.today(), customer_id=customer.id))
    session.commit()
    assert invoice_repo.get_next_sequence(company.id, "INVO") == 3

    # Document 3 created with Format 5: INVO/2026-27/0003
    session.add(Invoice(company_id=company.id, invoice_number="INVO/2026-27/0003", invoice_date=date.today(), customer_id=customer.id))
    session.commit()
    assert invoice_repo.get_next_sequence(company.id, "INVO") == 4

    # Document 4 created with Format 2: INVO/26-27/0004
    session.add(Invoice(company_id=company.id, invoice_number="INVO/26-27/0004", invoice_date=date.today(), customer_id=customer.id))
    session.commit()
    assert invoice_repo.get_next_sequence(company.id, "INVO") == 5

    # Document 5 created with Format 4: INVO_0005_26-27
    session.add(Invoice(company_id=company.id, invoice_number="INVO_0005_26-27", invoice_date=date.today(), customer_id=customer.id))
    session.commit()
    assert invoice_repo.get_next_sequence(company.id, "INVO") == 6


def test_sequence_above_9999():
    from app.utils.document_number import format_document_number, DocumentNumberFormat
    test_date = date(2026, 11, 11)

    f1 = format_document_number("INVO", 10000, DocumentNumberFormat.PREFIX_SEQ_FY_SHORT.value, doc_date=test_date)
    assert f1 == "INVO/10000/26-27"

    f2 = format_document_number("INVO", 123456, DocumentNumberFormat.PREFIX_FY_SHORT_SEQ.value, doc_date=test_date)
    assert f2 == "INVO/26-27/123456"


def test_financial_year_boundary_resolution():
    from app.utils.document_number import resolve_financial_years

    # March 31, 2027 belongs to 2026-27 / 26-27
    fy_full_mar, fy_short_mar = resolve_financial_years(date(2027, 3, 31))
    assert fy_full_mar == "2026-27"
    assert fy_short_mar == "26-27"

    # April 1, 2027 belongs to 2027-28 / 27-28
    fy_full_apr, fy_short_apr = resolve_financial_years(date(2027, 4, 1))
    assert fy_full_apr == "2027-28"
    assert fy_short_apr == "27-28"


def test_legacy_format_compatibility(db_session, invoice_repo):
    """Verify legacy 3-digit format parses cleanly without resetting sequence."""
    session = db_session.get_scoped_session()
    company = create_test_company(session, "Legacy Co")
    customer = create_test_customer(session, company.id, "Customer Leg")

    # Legacy 3-digit invoice
    session.add(Invoice(company_id=company.id, invoice_number="INV/2026-27/007", invoice_date=date.today(), customer_id=customer.id))
    session.commit()

    assert invoice_repo.get_next_sequence(company.id, "INV") == 8


def test_company_schema_format_validation():
    """Verify CompanyCreate and CompanyUpdate validate document number formats."""
    from pydantic import ValidationError
    from app.api.schemas.company import CompanyCreate, CompanyUpdate
    from app.utils.document_number import DocumentNumberFormat

    for fmt in DocumentNumberFormat:
        c = CompanyCreate(name="Valid Co", invoice_number_format=fmt.value, quotation_number_format=fmt.value)
        assert c.invoice_number_format == fmt.value
        u = CompanyUpdate(invoice_number_format=fmt.value, quotation_number_format=fmt.value)
        assert u.quotation_number_format == fmt.value

    with pytest.raises(ValidationError):
        CompanyCreate(name="Invalid Co", invoice_number_format="INVALID_FORMAT")

    with pytest.raises(ValidationError):
        CompanyUpdate(quotation_number_format="BAD_FORMAT")


def test_invoice_sequence_respects_doc_date_fy(db_session, invoice_repo):
    """Verify invoice sequence calculation uses the financial year of doc_date."""
    session = db_session.get_scoped_session()
    company = create_test_company(session, "FY Boundary Co")
    customer = create_test_customer(session, company.id, "Customer FY")

    session.add(Invoice(company_id=company.id, invoice_number="INVO/0001/26-27", invoice_date=date(2027, 3, 31), customer_id=customer.id))
    session.commit()

    # March 31, 2027 -> still FY 26-27 -> next sequence is 2
    assert invoice_repo.get_next_sequence(company.id, "INVO", doc_date=date(2027, 3, 31)) == 2
    # April 1, 2027 -> new FY 27-28 -> starts at sequence 1
    assert invoice_repo.get_next_sequence(company.id, "INVO", doc_date=date(2027, 4, 1)) == 1


def test_quotation_service_formats_and_continuity(db_session):
    """Verify QuotationService generates canonical numbers and keeps sequence continuity on format switch."""
    from app.repositories.quotation_repository import QuotationRepository
    from app.repositories.project_repository import ProjectRepository
    from app.services.quotation_service import QuotationService
    from app.utils.document_number import DocumentNumberFormat

    session = db_session.get_scoped_session()
    company = create_test_company(session, "Quotation Co")
    company.quotation_prefix = "QUOT"
    company.quotation_number_format = DocumentNumberFormat.PREFIX_SEQ_FY_SHORT.value
    customer = create_test_customer(session, company.id, "Customer Q")
    session.commit()

    q_repo = QuotationRepository(session)
    p_repo = ProjectRepository(session)
    q_service = QuotationService(q_repo, p_repo)
    test_date = date(2026, 11, 11)

    q1 = q_service.create_quotation(company.id, {"customer_id": customer.id, "document_date": test_date})
    assert q1.document_number == "QUOT/0001/26-27"

    # Switch quotation format to hyphen
    company.quotation_number_format = DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_HYPHEN.value
    session.commit()

    q2 = q_service.create_quotation(company.id, {"customer_id": customer.id, "document_date": test_date})
    assert q2.document_number == "QUOT-0002-26-27"

    # Switch quotation format to full FY
    company.quotation_number_format = DocumentNumberFormat.PREFIX_FY_FULL_SEQ.value
    session.commit()

    q3 = q_service.create_quotation(company.id, {"customer_id": customer.id, "document_date": test_date})
    assert q3.document_number == "QUOT/2026-27/0003"


