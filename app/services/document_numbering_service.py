"""
ZenithX ERP — Document Numbering Service

Provides safe, traceable, and transactional preview and application of configurable
document numbering formats across historical and future Invoices and Quotations.
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.company import Company
from app.models.invoice import Invoice, InvoiceStatus
from app.models.quotation import Quotation, QuotationStatus
from app.models.audit_log import AuditLog
from app.core.exceptions import EntityNotFoundError, ValidationError, IntegrityError
from app.utils.document_number import (
    DocumentNumberFormat,
    extract_document_parts,
    convert_document_number,
    calculate_next_sequence,
    resolve_financial_years,
)
from app.api.schemas.document_numbering import (
    NumberingDocumentType,
    NumberingScope,
    NumberingPreviewRequest,
    NumberingPreviewResponse,
    NumberingPreviewItem,
    NumberingApplyRequest,
    NumberingApplyResponse,
)


class DocumentNumberingService:
    """Service handling preview, collision detection, and transactional execution

    of historical document numbering conversions.
    """

    def __init__(self, session: Session):
        self._session = session

    def preview_conversion(
        self,
        company_id: str,
        request: NumberingPreviewRequest,
    ) -> NumberingPreviewResponse:
        """Simulate and validate the conversion of existing documents without modifying the database."""
        company = self._session.query(Company).filter_by(id=company_id).first()
        if not company:
            raise EntityNotFoundError("Company", company_id)

        doc_type = request.document_type
        target_format = request.target_format

        # Resolve target prefix
        if request.target_prefix and request.target_prefix.strip():
            prefix = request.target_prefix.strip()
        else:
            if doc_type == NumberingDocumentType.INVOICE:
                prefix = company.invoice_prefix or "INV"
            else:
                prefix = company.quotation_prefix or "QTN"

        # Fetch all documents for this company (including soft-deleted to ensure complete visibility)
        if doc_type == NumberingDocumentType.INVOICE:
            stmt = select(Invoice).where(Invoice.company_id == company_id).order_by(Invoice.invoice_date.asc(), Invoice.invoice_number.asc())
            records = list(self._session.execute(stmt).scalars().all())
        else:
            stmt = select(Quotation).where(Quotation.company_id == company_id).order_by(Quotation.document_date.asc(), Quotation.document_number.asc())
            records = list(self._session.execute(stmt).scalars().all())

        items: List[NumberingPreviewItem] = []
        proposed_counts = Counter()
        existing_doc_numbers = {
            (r.invoice_number if doc_type == NumberingDocumentType.INVOICE else r.document_number)
            for r in records
        }

        total_count = len(records)
        draft_count = 0
        issued_count = 0
        unconvertible_count = 0

        for doc in records:
            if doc_type == NumberingDocumentType.INVOICE:
                doc_id = doc.id
                current_num = doc.invoice_number
                doc_date = doc.invoice_date
                status_str = doc.status.value if hasattr(doc.status, "value") else str(doc.status)
                is_draft = (doc.status == InvoiceStatus.DRAFT)
            else:
                doc_id = doc.id
                current_num = doc.document_number
                doc_date = doc.document_date
                status_str = doc.status.value if hasattr(doc.status, "value") else str(doc.status)
                is_draft = (doc.status == QuotationStatus.DRAFT)

            if is_draft:
                draft_count += 1
            else:
                issued_count += 1

            # Scope filtering
            if request.scope == NumberingScope.DRAFTS_ONLY and not is_draft:
                items.append(
                    NumberingPreviewItem(
                        id=doc_id,
                        current_number=current_num,
                        proposed_number=None,
                        document_date=doc_date.isoformat() if doc_date else None,
                        status=status_str,
                        is_draft=is_draft,
                        can_convert=False,
                        reason="Excluded: Drafts-only scope selected",
                    )
                )
                continue

            # Extract parts
            parts = extract_document_parts(current_num, fallback_prefix=prefix)
            if not parts:
                unconvertible_count += 1
                items.append(
                    NumberingPreviewItem(
                        id=doc_id,
                        current_number=current_num,
                        proposed_number=None,
                        document_date=doc_date.isoformat() if doc_date else None,
                        status=status_str,
                        is_draft=is_draft,
                        can_convert=False,
                        reason="Unparseable sequence: document number cannot be safely decomposed into a sequence integer",
                    )
                )
                continue

            orig_prefix, orig_fy, seq = parts
            proposed = convert_document_number(
                current_number=current_num,
                target_format=target_format,
                doc_date=doc_date,
                target_prefix=prefix,
            )

            if not proposed:
                unconvertible_count += 1
                items.append(
                    NumberingPreviewItem(
                        id=doc_id,
                        current_number=current_num,
                        proposed_number=None,
                        document_date=doc_date.isoformat() if doc_date else None,
                        sequence=seq,
                        status=status_str,
                        is_draft=is_draft,
                        can_convert=False,
                        reason="Formatting error: unable to generate proposed document number",
                    )
                )
                continue

            # Resolve FY string for preview
            if orig_fy and "-" in orig_fy:
                fy_display = orig_fy
            else:
                _, fy_display = resolve_financial_years(doc_date)

            proposed_counts[proposed] += 1
            items.append(
                NumberingPreviewItem(
                    id=doc_id,
                    current_number=current_num,
                    proposed_number=proposed,
                    document_date=doc_date.isoformat() if doc_date else None,
                    financial_year=fy_display,
                    sequence=seq,
                    status=status_str,
                    is_draft=is_draft,
                    can_convert=True,
                    reason=None,
                )
            )

        # Collision detection
        has_conflicts = False
        conflict_messages: List[str] = []

        # Check for duplicates among proposed numbers within the batch
        duplicate_proposed = {num for num, count in proposed_counts.items() if count > 1}
        if duplicate_proposed:
            has_conflicts = True
            for dup in sorted(duplicate_proposed):
                conflict_messages.append(f"Collision in proposed numbers: '{dup}' is proposed for multiple records.")

        # Flag individual items with conflicts
        for item in items:
            if item.proposed_number in duplicate_proposed:
                item.can_convert = False
                item.reason = f"Collision conflict: proposed number '{item.proposed_number}' is not unique."

        return NumberingPreviewResponse(
            document_type=doc_type.value,
            target_format=target_format,
            target_prefix=prefix,
            total_count=total_count,
            draft_count=draft_count,
            issued_count=issued_count,
            unconvertible_count=unconvertible_count,
            has_conflicts=has_conflicts,
            conflict_messages=conflict_messages,
            items=items,
        )

    def apply_conversion(
        self,
        company_id: str,
        request: NumberingApplyRequest,
        user_id: Optional[str] = None,
    ) -> NumberingApplyResponse:
        """Apply document numbering conversion atomically within a database transaction."""
        if not request.confirm:
            raise ValidationError("Explicit confirmation is required to apply historical document numbering conversion.")

        # Run preview to get validated proposed mapping and check for conflicts
        preview_req = NumberingPreviewRequest(
            document_type=request.document_type,
            target_format=request.target_format,
            target_prefix=request.target_prefix,
            scope=request.scope,
        )
        preview = self.preview_conversion(company_id, preview_req)

        if preview.has_conflicts:
            raise IntegrityError(f"Cannot apply numbering conversion due to collisions: {'; '.join(preview.conflict_messages)}")

        # Determine items to convert based on include_issued policy
        convertible_items: List[NumberingPreviewItem] = []
        for item in preview.items:
            if not item.can_convert or not item.proposed_number:
                continue
            if not item.is_draft and not request.include_issued:
                # User did not authorize modifying issued documents
                continue
            convertible_items.append(item)

        doc_type = request.document_type
        converted_count = 0
        skipped_count = preview.total_count - len(convertible_items)

        # Atomic execution inside database transaction
        try:
            company = self._session.query(Company).filter_by(id=company_id).with_for_update().first()
            if not company:
                raise EntityNotFoundError("Company", company_id)

            for item in convertible_items:
                if doc_type == NumberingDocumentType.INVOICE:
                    doc = self._session.query(Invoice).filter_by(id=item.id, company_id=company_id).first()
                    if not doc:
                        continue
                    old_number = doc.invoice_number
                    # Preserve original document number if first conversion
                    if not getattr(doc, "original_document_number", None):
                        doc.original_document_number = old_number
                    doc.invoice_number = item.proposed_number
                else:
                    doc = self._session.query(Quotation).filter_by(id=item.id, company_id=company_id).first()
                    if not doc:
                        continue
                    old_number = doc.document_number
                    if not getattr(doc, "original_document_number", None):
                        doc.original_document_number = old_number
                    doc.document_number = item.proposed_number

                # Record immutable AuditLog entry
                audit = AuditLog(
                    user_id=user_id,
                    company_id=company_id,
                    action="renumber",
                    entity_type="Invoice" if doc_type == NumberingDocumentType.INVOICE else "Quotation",
                    entity_id=item.id,
                    old_value=json.dumps({"document_number": old_number, "status": item.status}),
                    new_value=json.dumps({"document_number": item.proposed_number, "format": request.target_format}),
                    description=f"Batch renumbered from {old_number} to {item.proposed_number} (Format: {request.target_format})",
                )
                self._session.add(audit)
                converted_count += 1

            # Update company configuration preference
            if doc_type == NumberingDocumentType.INVOICE:
                company.invoice_number_format = request.target_format
                if request.target_prefix and request.target_prefix.strip():
                    company.invoice_prefix = request.target_prefix.strip()
            else:
                company.quotation_number_format = request.target_format
                if request.target_prefix and request.target_prefix.strip():
                    company.quotation_prefix = request.target_prefix.strip()

            self._session.flush()
            self._session.commit()
        except Exception as e:
            self._session.rollback()
            raise IntegrityError(f"Numbering conversion failed and was rolled back safely: {str(e)}")

        # Calculate next sequence under the new configuration
        prefix_used = preview.target_prefix
        if doc_type == NumberingDocumentType.INVOICE:
            stmt = select(Invoice.invoice_number).where(Invoice.company_id == company_id)
            existing = list(self._session.execute(stmt).scalars().all())
        else:
            stmt = select(Quotation.document_number).where(Quotation.company_id == company_id)
            existing = list(self._session.execute(stmt).scalars().all())

        next_seq = calculate_next_sequence(existing, prefix=prefix_used)

        return NumberingApplyResponse(
            success=True,
            document_type=doc_type.value,
            format_applied=request.target_format,
            prefix_applied=prefix_used,
            converted_count=converted_count,
            skipped_count=skipped_count,
            next_sequence=next_seq,
            message=f"Successfully applied format to {converted_count} documents. Next new document will be sequence {next_seq:04d}.",
        )
