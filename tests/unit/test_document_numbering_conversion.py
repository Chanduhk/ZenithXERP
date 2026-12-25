"""
Unit and Integration Tests for Historical Document Numbering Conversion

Tests previewing, sequence preservation, collision detection, draft vs issued scoping,
atomic transaction rollback, and subsequent sequence continuity across all 5 formats.
"""

import pytest
import json
from datetime import date
from sqlalchemy.orm import Session

from app.models.company import Company
from app.models.customer import Customer
from app.models.invoice import Invoice, InvoiceStatus, InvoiceType
from app.models.quotation import Quotation, QuotationStatus
from app.models.audit_log import AuditLog
from app.utils.document_number import (
    DocumentNumberFormat,
    extract_document_parts,
    convert_document_number,
    calculate_next_sequence,
)
from app.api.schemas.document_numbering import (
    NumberingDocumentType,
    NumberingScope,
    NumberingPreviewRequest,
    NumberingApplyRequest,
)
from app.services.document_numbering_service import DocumentNumberingService
from app.services.invoice_service import InvoiceService
from app.services.quotation_service import QuotationService
from app.core.exceptions import ValidationError, IntegrityError


def create_test_company(session: Session, name: str = "Test Co", inv_prefix: str = "INVO", quot_prefix: str = "QUOT") -> Company:
    company = Company(
        name=name,
        currency="INR",
        invoice_prefix=inv_prefix,
        quotation_prefix=quot_prefix,
        invoice_number_format=DocumentNumberFormat.PREFIX_SEQ_FY_SHORT.value,
        quotation_number_format=DocumentNumberFormat.PREFIX_SEQ_FY_SHORT.value,
    )
    session.add(company)
    session.commit()
    return company


def create_test_customer(session: Session, company_id: str, name: str = "Test Customer") -> Customer:
    customer = Customer(
        company_id=company_id,
        name=name,
        email="test@example.com",
    )
    session.add(customer)
    session.commit()
    return customer


# ── 1. Unit Tests for Extractor & Converter ──────────────────────────────────


def test_extract_document_parts_all_formats():
    # Format 1: PREFIX/SEQ/FY_SHORT
    p1 = extract_document_parts("INVO/0001/26-27")
    assert p1 == ("INVO", "26-27", 1)

    # Format 2: PREFIX/FY_SHORT/SEQ
    p2 = extract_document_parts("INVO/26-27/0002")
    assert p2 == ("INVO", "26-27", 2)

    # Format 3: PREFIX-SEQ-FY_SHORT
    p3 = extract_document_parts("INVO-0003-26-27")
    assert p3 == ("INVO", "26-27", 3)

    # Format 4: PREFIX_SEQ_FY_SHORT
    p4 = extract_document_parts("INVO_0004_26-27")
    assert p4 == ("INVO", "26-27", 4)

    # Format 5: PREFIX/FY_FULL/SEQ
    p5 = extract_document_parts("INVO/2026-27/0005")
    assert p5 == ("INVO", "2026-27", 5)

    # Legacy 3-digit
    p6 = extract_document_parts("INV/2026-27/007")
    assert p6 == ("INV", "2026-27", 7)

    # Legacy Quotation: QTN/2026/0001
    p7 = extract_document_parts("QTN/2026/0001")
    assert p7 == ("QTN", "2026", 1)

    # Legacy simple: INV-042
    p8 = extract_document_parts("INV-042")
    assert p8 == ("INV", None, 42)

    # Sequence > 9999
    p9 = extract_document_parts("INVO/10500/26-27")
    assert p9 == ("INVO", "26-27", 10500)

    # Unparseable strings must return None
    assert extract_document_parts("INV-TEST-901e77ea") is None
    assert extract_document_parts("CUSTOM_NO_NUMBER") is None
    assert extract_document_parts("") is None


def test_convert_document_number():
    # Convert Format 1 to Format 3
    res1 = convert_document_number("INVO/0001/26-27", DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_HYPHEN.value)
    assert res1 == "INVO-0001-26-27"

    # Convert Format 3 to Format 5
    res2 = convert_document_number("INVO-0002-26-27", DocumentNumberFormat.PREFIX_FY_FULL_SEQ.value)
    assert res2 == "INVO/2026-27/0002"

    # Convert Format 5 to Format 2
    res3 = convert_document_number("INVO/2026-27/0003", DocumentNumberFormat.PREFIX_FY_SHORT_SEQ.value)
    assert res3 == "INVO/26-27/0003"

    # Convert legacy 3-digit with prefix change
    res4 = convert_document_number("INV/2026-27/004", DocumentNumberFormat.PREFIX_SEQ_FY_SHORT.value, target_prefix="INVO")
    assert res4 == "INVO/0004/26-27"

    # Convert legacy quotation with date-based FY derivation
    res5 = convert_document_number("QTN/2026/0001", DocumentNumberFormat.PREFIX_SEQ_FY_SHORT.value, doc_date=date(2026, 8, 15))
    assert res5 == "QTN/0001/26-27"

    # Convert sequence > 9999 without truncation
    res6 = convert_document_number("INVO/10000/26-27", DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_HYPHEN.value)
    assert res6 == "INVO-10000-26-27"

    # Unparseable returns None
    assert convert_document_number("INV-TEST-901e77ea", DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_HYPHEN.value) is None


# ── 2. Service Preview Tests ─────────────────────────────────────────────────


def test_preview_conversion_counts_and_unparseable(db_session):
    session = db_session.get_scoped_session()
    company = create_test_company(session, "Preview Co", inv_prefix="INVO")
    customer = create_test_customer(session, company.id, "Customer Prev")

    # Invoices: 2 drafts, 2 issued, 1 unparseable
    inv1 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0001/26-27", invoice_date=date(2026, 8, 1), status=InvoiceStatus.DRAFT)
    inv2 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0002/26-27", invoice_date=date(2026, 8, 2), status=InvoiceStatus.DRAFT)
    inv3 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0003/26-27", invoice_date=date(2026, 8, 3), status=InvoiceStatus.PAID)
    inv4 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0004/26-27", invoice_date=date(2026, 8, 4), status=InvoiceStatus.PENDING)
    inv5 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INV-TEST-901e77ea", invoice_date=date(2026, 8, 5), status=InvoiceStatus.DRAFT)
    session.add_all([inv1, inv2, inv3, inv4, inv5])
    session.commit()

    service = DocumentNumberingService(session)

    # Preview Scope: ALL
    req_all = NumberingPreviewRequest(
        document_type=NumberingDocumentType.INVOICE,
        target_format=DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_HYPHEN.value,
        scope=NumberingScope.ALL,
    )
    res_all = service.preview_conversion(company.id, req_all)

    assert res_all.total_count == 5
    assert res_all.draft_count == 3
    assert res_all.issued_count == 2
    assert res_all.unconvertible_count == 1
    assert res_all.has_conflicts is False

    # Check unparseable item
    unp_item = next(i for i in res_all.items if i.current_number == "INV-TEST-901e77ea")
    assert unp_item.can_convert is False
    assert unp_item.proposed_number is None

    # Check convertible item
    conv_item = next(i for i in res_all.items if i.current_number == "INVO/0001/26-27")
    assert conv_item.can_convert is True
    assert conv_item.proposed_number == "INVO-0001-26-27"
    assert conv_item.sequence == 1

    # Preview Scope: DRAFTS ONLY
    req_drafts = NumberingPreviewRequest(
        document_type=NumberingDocumentType.INVOICE,
        target_format=DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_HYPHEN.value,
        scope=NumberingScope.DRAFTS_ONLY,
    )
    res_drafts = service.preview_conversion(company.id, req_drafts)
    # Issued records must be excluded
    issued_item = next(i for i in res_drafts.items if i.current_number == "INVO/0003/26-27")
    assert issued_item.can_convert is False
    assert "Drafts-only" in (issued_item.reason or "")


def test_preview_collision_detection(db_session):
    session = db_session.get_scoped_session()
    company = create_test_company(session, "Collision Co", inv_prefix="INVO")
    customer = create_test_customer(session, company.id, "Customer Col")

    # Suppose two invoices somehow both have sequence 1 (e.g. one in Format 1 and one in Format 2)
    inv1 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0001/26-27", invoice_date=date(2026, 8, 1), status=InvoiceStatus.DRAFT)
    inv2 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/26-27/0001", invoice_date=date(2026, 8, 2), status=InvoiceStatus.DRAFT)
    session.add_all([inv1, inv2])
    session.commit()

    service = DocumentNumberingService(session)
    req = NumberingPreviewRequest(
        document_type=NumberingDocumentType.INVOICE,
        target_format=DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_HYPHEN.value,
        scope=NumberingScope.ALL,
    )
    res = service.preview_conversion(company.id, req)

    # Both would map to INVO-0001-26-27 -> collision!
    assert res.has_conflicts is True
    assert len(res.conflict_messages) > 0


# ── 3. Service Apply & Sequence Continuity Tests ──────────────────────────────


def test_apply_conversion_and_sequence_continuity(db_session):
    """Verify that applying conversion renumbers documents, preserves original sequences,

    records audit logs, preserves original_document_number, and newly created invoices
    continue from the highest existing sequence.
    """
    session = db_session.get_scoped_session()
    company = create_test_company(session, "Apply Co", inv_prefix="INVO")
    customer = create_test_customer(session, company.id, "Customer App")

    # Create sequence with gaps: 0001, 0002, 0005, 0008
    inv1 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0001/26-27", invoice_date=date(2026, 8, 1), status=InvoiceStatus.DRAFT)
    inv2 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0002/26-27", invoice_date=date(2026, 8, 2), status=InvoiceStatus.DRAFT)
    inv5 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0005/26-27", invoice_date=date(2026, 8, 3), status=InvoiceStatus.PAID)
    inv8 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0008/26-27", invoice_date=date(2026, 8, 4), status=InvoiceStatus.PENDING)
    # Plus one unparseable
    inv_unp = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INV-TEST-901e77ea", invoice_date=date(2026, 8, 5), status=InvoiceStatus.DRAFT)
    session.add_all([inv1, inv2, inv5, inv8, inv_unp])
    session.commit()

    service = DocumentNumberingService(session)

    apply_req = NumberingApplyRequest(
        document_type=NumberingDocumentType.INVOICE,
        target_format=DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_HYPHEN.value,
        scope=NumberingScope.ALL,
        include_issued=True,
        confirm=True,
    )
    apply_res = service.apply_conversion(company.id, apply_req, user_id="user-123")

    assert apply_res.success is True
    assert apply_res.converted_count == 4
    assert apply_res.skipped_count == 1

    # Reload records
    session.refresh(inv1)
    session.refresh(inv2)
    session.refresh(inv5)
    session.refresh(inv8)
    session.refresh(inv_unp)

    # Sequences must be preserved under the new format
    assert inv1.invoice_number == "INVO-0001-26-27"
    assert inv2.invoice_number == "INVO-0002-26-27"
    assert inv5.invoice_number == "INVO-0005-26-27"
    assert inv8.invoice_number == "INVO-0008-26-27"
    assert inv_unp.invoice_number == "INV-TEST-901e77ea"  # Unchanged!

    # Check original_document_number preserved
    assert inv1.original_document_number == "INVO/0001/26-27"
    assert inv5.original_document_number == "INVO/0005/26-27"

    # Check audit log records created
    logs = session.query(AuditLog).filter_by(company_id=company.id, action="renumber").all()
    assert len(logs) == 4

    # MANDATORY CHECK: Next newly created invoice MUST continue from max(sequence) + 1 = 8 + 1 = 9
    assert apply_res.next_sequence == 9

    # Now create next invoice via InvoiceRepository/calculate_next_sequence
    from app.repositories.invoice_repository import InvoiceRepository
    repo = InvoiceRepository(session)
    next_seq = repo.get_next_sequence(company.id, "INVO", doc_date=date(2026, 8, 10))
    assert next_seq == 9


def test_apply_conversion_drafts_only_protects_issued(db_session):
    session = db_session.get_scoped_session()
    company = create_test_company(session, "Drafts Only Co", inv_prefix="INVO")
    customer = create_test_customer(session, company.id, "Customer D")

    # 1 Draft, 1 Paid
    inv_draft = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0001/26-27", invoice_date=date(2026, 8, 1), status=InvoiceStatus.DRAFT)
    inv_paid = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0002/26-27", invoice_date=date(2026, 8, 2), status=InvoiceStatus.PAID)
    session.add_all([inv_draft, inv_paid])
    session.commit()

    service = DocumentNumberingService(session)

    # Convert with include_issued = False
    apply_req = NumberingApplyRequest(
        document_type=NumberingDocumentType.INVOICE,
        target_format=DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_HYPHEN.value,
        scope=NumberingScope.DRAFTS_ONLY,
        include_issued=False,
        confirm=True,
    )
    apply_res = service.apply_conversion(company.id, apply_req)

    assert apply_res.converted_count == 1
    session.refresh(inv_draft)
    session.refresh(inv_paid)

    # Draft converted, Paid untouched
    assert inv_draft.invoice_number == "INVO-0001-26-27"
    assert inv_paid.invoice_number == "INVO/0002/26-27"


def test_quotation_conversion_and_continuity(db_session):
    """Verify Quotation conversion works identically and independently of invoices."""
    session = db_session.get_scoped_session()
    company = create_test_company(session, "Quotation Convert Co", quot_prefix="QTN")
    customer = create_test_customer(session, company.id, "Customer QC")

    q1 = Quotation(company_id=company.id, customer_id=customer.id, document_number="QTN/0001/26-27", document_date=date(2026, 8, 1), status=QuotationStatus.DRAFT)
    q2 = Quotation(company_id=company.id, customer_id=customer.id, document_number="QTN/0002/26-27", document_date=date(2026, 8, 2), status=QuotationStatus.SENT)
    q3 = Quotation(company_id=company.id, customer_id=customer.id, document_number="QTN/0003/26-27", document_date=date(2026, 8, 3), status=QuotationStatus.ACCEPTED)
    session.add_all([q1, q2, q3])
    session.commit()

    service = DocumentNumberingService(session)

    apply_req = NumberingApplyRequest(
        document_type=NumberingDocumentType.QUOTATION,
        target_format=DocumentNumberFormat.PREFIX_FY_FULL_SEQ.value,  # Format 5
        scope=NumberingScope.ALL,
        include_issued=True,
        confirm=True,
    )
    apply_res = service.apply_conversion(company.id, apply_req)

    assert apply_res.converted_count == 3
    session.refresh(q1)
    session.refresh(q2)
    session.refresh(q3)

    assert q1.document_number == "QTN/2026-27/0001"
    assert q2.document_number == "QTN/2026-27/0002"
    assert q3.document_number == "QTN/2026-27/0003"
    assert apply_res.next_sequence == 4


def test_multi_financial_year_isolation(db_session):
    """Verify that documents across different financial years preserve their respective FY."""
    session = db_session.get_scoped_session()
    company = create_test_company(session, "Multi FY Co", inv_prefix="INVO")
    customer = create_test_customer(session, company.id, "Customer MFY")

    # Document in FY 25-26
    inv_25 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0001/25-26", invoice_date=date(2025, 8, 1), status=InvoiceStatus.DRAFT)
    # Document in FY 26-27
    inv_26 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0001/26-27", invoice_date=date(2026, 8, 1), status=InvoiceStatus.DRAFT)
    session.add_all([inv_25, inv_26])
    session.commit()

    service = DocumentNumberingService(session)

    apply_req = NumberingApplyRequest(
        document_type=NumberingDocumentType.INVOICE,
        target_format=DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_HYPHEN.value,
        scope=NumberingScope.ALL,
        include_issued=True,
        confirm=True,
    )
    service.apply_conversion(company.id, apply_req)

    session.refresh(inv_25)
    session.refresh(inv_26)

    # Respective financial years preserved
    assert inv_25.invoice_number == "INVO-0001-25-26"
    assert inv_26.invoice_number == "INVO-0001-26-27"


# ── 4. Atomic Rollback, Isolation & API Integration Tests ────────────────────


def test_atomic_transaction_rollback(db_session, monkeypatch):
    """Verify that any database or operational failure during conversion rolls back
    the transaction completely, leaving all document numbers untouched.
    """
    session = db_session.get_scoped_session()
    company = create_test_company(session, "Rollback Co", inv_prefix="INVO")
    customer = create_test_customer(session, company.id, "Customer Rollback")

    inv1 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0001/26-27", invoice_date=date(2026, 8, 1), status=InvoiceStatus.DRAFT)
    inv2 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0002/26-27", invoice_date=date(2026, 8, 2), status=InvoiceStatus.DRAFT)
    session.add_all([inv1, inv2])
    session.commit()

    service = DocumentNumberingService(session)

    # Monkeypatch session.commit to simulate database failure during commit
    def mock_commit():
        raise RuntimeError("Simulated Database I/O Failure")

    monkeypatch.setattr(session, "commit", mock_commit)

    apply_req = NumberingApplyRequest(
        document_type=NumberingDocumentType.INVOICE,
        target_format=DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_HYPHEN.value,
        scope=NumberingScope.ALL,
        include_issued=True,
        confirm=True,
    )

    with pytest.raises(IntegrityError, match="Numbering conversion failed and was rolled back safely"):
        service.apply_conversion(company.id, apply_req)

    # Undo monkeypatch to inspect clean state
    monkeypatch.undo()

    from sqlalchemy import text
    raw_num1 = session.execute(text("SELECT invoice_number FROM invoices WHERE id = :id"), {"id": inv1.id}).scalar()
    session.expire_all()
    refreshed_inv1 = session.query(Invoice).filter_by(id=inv1.id).first()
    refreshed_inv2 = session.query(Invoice).filter_by(id=inv2.id).first()

    assert raw_num1 == "INVO/0001/26-27"
    assert refreshed_inv1.invoice_number == "INVO/0001/26-27"
    assert refreshed_inv2.invoice_number == "INVO/0002/26-27"
    assert refreshed_inv2.invoice_number == "INVO/0002/26-27"
    assert refreshed_inv1.original_document_number is None
    assert refreshed_inv2.original_document_number is None

    # Verify no audit logs were written
    logs = session.query(AuditLog).filter_by(company_id=company.id, action="renumber").all()
    assert len(logs) == 0


def test_multi_company_isolation(db_session):
    """Verify that renumbering documents in Company A has zero effect on Company B."""
    session = db_session.get_scoped_session()
    comp_a = create_test_company(session, "Company Alpha", inv_prefix="INVO")
    comp_b = create_test_company(session, "Company Beta", inv_prefix="INVO")

    cust_a = create_test_customer(session, comp_a.id, "Cust Alpha")
    cust_b = create_test_customer(session, comp_b.id, "Cust Beta")

    # Company A invoices
    inv_a1 = Invoice(company_id=comp_a.id, customer_id=cust_a.id, invoice_number="INVO/0001/26-27", invoice_date=date(2026, 8, 1), status=InvoiceStatus.DRAFT)
    inv_a2 = Invoice(company_id=comp_a.id, customer_id=cust_a.id, invoice_number="INVO/0002/26-27", invoice_date=date(2026, 8, 2), status=InvoiceStatus.DRAFT)

    # Company B invoices
    inv_b1 = Invoice(company_id=comp_b.id, customer_id=cust_b.id, invoice_number="INVO/0001/26-27", invoice_date=date(2026, 8, 1), status=InvoiceStatus.DRAFT)
    inv_b2 = Invoice(company_id=comp_b.id, customer_id=cust_b.id, invoice_number="INVO/0002/26-27", invoice_date=date(2026, 8, 2), status=InvoiceStatus.DRAFT)

    session.add_all([inv_a1, inv_a2, inv_b1, inv_b2])
    session.commit()

    service = DocumentNumberingService(session)

    # Renumber only Company A to Format 3
    apply_req = NumberingApplyRequest(
        document_type=NumberingDocumentType.INVOICE,
        target_format=DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_HYPHEN.value,
        scope=NumberingScope.ALL,
        include_issued=True,
        confirm=True,
    )
    res_a = service.apply_conversion(comp_a.id, apply_req)
    assert res_a.converted_count == 2
    assert res_a.next_sequence == 3

    session.refresh(inv_a1)
    session.refresh(inv_a2)
    session.refresh(inv_b1)
    session.refresh(inv_b2)

    # Company A updated
    assert inv_a1.invoice_number == "INVO-0001-26-27"
    assert inv_a2.invoice_number == "INVO-0002-26-27"

    # Company B untouched
    assert inv_b1.invoice_number == "INVO/0001/26-27"
    assert inv_b2.invoice_number == "INVO/0002/26-27"
    assert inv_b1.original_document_number is None

    # Company B next sequence is still 3
    from app.repositories.invoice_repository import InvoiceRepository
    repo = InvoiceRepository(session)
    assert repo.get_next_sequence(comp_b.id, "INVO", doc_date=date(2026, 8, 10)) == 3


def test_api_numbering_preview_and_apply(db_session, test_config):
    """Verify that the FastAPI endpoints for numbering preview and apply work via HTTP client."""
    from fastapi.testclient import TestClient
    from app.api.main import app
    from app.core.di_container import DIContainer
    from app.repositories.api_user_repository import ApiUserRepository
    from app.core.providers.api_auth_provider import ApiAuthProvider
    from app.repositories.company_repository import CompanyRepository
    from app.models.api_user import ApiUser, ApiUserCompanyAccess
    from app.utils.crypto import hash_password

    session = db_session.get_scoped_session()
    company = create_test_company(session, "API Numbering Co", inv_prefix="INVO")
    customer = create_test_customer(session, company.id, "API Customer")

    inv1 = Invoice(company_id=company.id, customer_id=customer.id, invoice_number="INVO/0001/26-27", invoice_date=date(2026, 8, 1), status=InvoiceStatus.DRAFT)
    session.add(inv1)
    session.commit()

    # Create user & access
    password = "SecurePassword123!"
    user = ApiUser(username="numuser", password_hash=hash_password(password), is_active=True)
    session.add(user)
    session.commit()

    access = ApiUserCompanyAccess(api_user_id=user.id, company_id=company.id)
    session.add(access)
    session.commit()

    container = DIContainer()
    container.register_factory(ApiUserRepository, lambda c: ApiUserRepository(db_session.get_scoped_session()))
    container.register_factory(ApiAuthProvider, lambda c: ApiAuthProvider(c.resolve(ApiUserRepository)))
    container.register_factory(CompanyRepository, lambda c: CompanyRepository(db_session.get_scoped_session()))

    from app.api.dependencies import get_container
    app.dependency_overrides[get_container] = lambda: container

    import contextlib
    original_lifespan = app.router.lifespan_context

    @contextlib.asynccontextmanager
    async def mock_lifespan(app):
        yield

    app.router.lifespan_context = mock_lifespan

    try:
        with TestClient(app) as client:
            # Login
            login_resp = client.post("/api/v1/auth/token", data={"username": user.username, "password": password})
            assert login_resp.status_code == 200
            token = login_resp.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}", "X-Company-ID": company.id}

            # Preview
            preview_payload = {
                "document_type": "invoice",
                "target_format": "PREFIX_SEQ_FY_SHORT_HYPHEN",
                "scope": "all",
            }
            prev_resp = client.post(f"/api/v1/companies/{company.id}/numbering/preview", json=preview_payload, headers=headers)
            assert prev_resp.status_code == 200
            p_data = prev_resp.json()
            assert p_data["total_count"] == 1
            assert p_data["draft_count"] == 1
            assert p_data["unconvertible_count"] == 0
            assert p_data["items"][0]["can_convert"] is True
            assert p_data["items"][0]["proposed_number"] == "INVO-0001-26-27"

            # Apply
            apply_payload = {
                "document_type": "invoice",
                "target_format": "PREFIX_SEQ_FY_SHORT_HYPHEN",
                "scope": "all",
                "include_issued": True,
                "confirm": True,
            }
            apply_resp = client.post(f"/api/v1/companies/{company.id}/numbering/apply", json=apply_payload, headers=headers)
            assert apply_resp.status_code == 200
            a_data = apply_resp.json()
            assert a_data["success"] is True
            assert a_data["converted_count"] == 1
            assert a_data["next_sequence"] == 2
    finally:
        app.dependency_overrides.clear()
        app.router.lifespan_context = original_lifespan

