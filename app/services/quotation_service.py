"""
ZenithX ERP — Quotation Service
"""

import logging
import uuid
from typing import Optional, Dict, Any, List
from datetime import date, timedelta
from pathlib import Path

from app.core.exceptions import ValidationError, IntegrityError, EntityNotFoundError
from app.models.quotation import Quotation, DocumentType, QuotationStatus
from app.models.quotation_room import QuotationRoom
from app.models.quotation_line_item import QuotationLineItem, LineItemType
from app.repositories.quotation_repository import QuotationRepository
from app.repositories.base_repository import BaseRepository
from app.models.project import Project
from app.config.app_config import AppConfig
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

class QuotationService:
    """Business logic for Quotations, Estimates, and BOQ."""

    def __init__(
        self,
        repo: QuotationRepository,
        project_repo: BaseRepository[Project],
        notification_service: NotificationService | None = None,
        pdf_service: Any = None,
    ):
        self._repo = repo
        self._project_repo = project_repo
        self._notification_service = notification_service
        self._pdf_service = pdf_service

    def create_quotation(self, company_id: str, data: Dict[str, Any]) -> Quotation:
        """Create a new Quotation/Estimate."""
        doc_number = data.get("document_number")
        if not doc_number:
            doc_number = self._next_document_number(company_id, data.get("document_date"))
            data = dict(data)
            data["document_number"] = doc_number

        if self._repo.get_by_document_number(company_id, doc_number):
            raise IntegrityError(f"Document {doc_number} already exists.")

        quotation = Quotation(company_id=company_id)
        quotation.update_from_dict(self._header_data(data))
        if not quotation.document_date:
            quotation.document_date = date.today()
        if not quotation.valid_until:
            quotation.valid_until = quotation.document_date + timedelta(days=30)
        if not quotation.document_type:
            quotation.document_type = DocumentType.QUOTATION
        self._replace_items(quotation, data.get("items") or [])
        self._recalculate_totals(quotation)
        created_quotation = self._repo.create(quotation)

        if self._notification_service:
            # Note: We don't have direct access to customer name here easily since it's lazy loaded
            # but we can get it from project_repo session if needed.
            self._notification_service.broadcast_event(
                company_id=company_id,
                event_type="quotation_created",
                title="New Quotation Created",
                message=f"Quotation {created_quotation.document_number} has been created.",
                severity="info",
                entity_type="quotation",
                entity_id=created_quotation.id
            )

        return created_quotation

    def build_preview_quotation(self, company_id: str, data: Dict[str, Any]) -> Quotation:
        """Build an in-memory quotation for preview calculations without saving."""
        customer_id = data.get("customer_id")
        if not customer_id:
            raise ValidationError("Customer is required to preview quotation.")

        # Since we just need the customer for PDF rendering, we can fetch it via project repo's session if needed,
        # but the PDF renderer only uses customer.name. Let's just create a dummy customer object
        # or fetch it if we had a customer repo.
        # Fetch customer via standard means if available
        # Wait, the Quotation PDF uses `quotation.customer`. Let's mock it if not available, or fetch it.
        # Actually, let's just populate the quotation object, the PDF rendering will try to access quotation.customer.

        quotation = Quotation(
            id="preview_id",
            company_id=company_id,
            status=QuotationStatus.DRAFT,
        )

        doc_number = data.get("document_number") or "PREVIEW"
        data = dict(data)
        data["document_number"] = doc_number

        quotation.update_from_dict(self._header_data(data))
        if not quotation.document_date:
            quotation.document_date = date.today()
        if not quotation.valid_until:
            quotation.valid_until = quotation.document_date + timedelta(days=30)
        if not quotation.document_type:
            quotation.document_type = DocumentType.QUOTATION

        self._replace_items(quotation, data.get("items") or [])
        self._recalculate_totals(quotation)

        # To make PDF preview work, we need customer object attached
        from app.models.customer import Customer
        customer = self._project_repo._session.query(Customer).filter_by(id=customer_id).first()
        if not customer:
            raise EntityNotFoundError("Customer", customer_id)
        quotation.customer = customer

        self._attach_tax_breakdown(quotation)

        return quotation

    def update_quotation(self, quotation_id: str, data: Dict[str, Any]) -> Quotation:
        quotation = self.get_quotation_details(quotation_id)
        quotation.update_from_dict(self._header_data(data))
        if "items" in data:
            quotation.rooms.clear()
            self._replace_items(quotation, data.get("items") or [])
        self._recalculate_totals(quotation)
        return self._repo.update(quotation)

    def delete_quotation(self, quotation_id: str) -> bool:
        return self._repo.soft_delete(quotation_id)

    def duplicate_quotation(self, quotation_id: str) -> Quotation:
        source = self.get_quotation_details(quotation_id)
        payload = {
            "customer_id": source.customer_id,
            "document_type": source.document_type,
            "document_date": date.today(),
            "valid_until": date.today() + timedelta(days=30),
            "status": QuotationStatus.DRAFT,
            "notes": source.notes,
            "terms_and_conditions": source.terms_and_conditions,
            "items": [
                {
                    "product_id": line.product_id,
                    "service_id": line.service_id,
                    "description": line.description,
                    "quantity": line.quantity,
                    "unit": line.unit,
                    "unit_price": line.unit_price,
                    "tax_rate": line.tax_rate,
                }
                for room in source.rooms
                for line in room.line_items
                if not getattr(line, "is_deleted", False)
            ],
        }
        return self.create_quotation(source.company_id, payload)

    def get_quotations(self, company_id: str, search_term: str = "") -> dict:
        rows = self._repo.get_quotations(company_id)
        if search_term:
            term = search_term.lower()
            rows = [
                row for row in rows
                if term in row.document_number.lower()
                or (row.customer and term in row.customer.name.lower())
            ]
        return {"items": rows, "total": len(rows), "page": 1, "per_page": len(rows) or 1, "total_pages": 1}

    def mark_converted(self, quotation_id: str) -> Quotation:
        quotation = self.get_quotation_details(quotation_id)
        quotation.status = QuotationStatus.CONVERTED_TO_INVOICE
        updated = self._repo.update(quotation)

        if self._notification_service:
            self._notification_service.broadcast_event(
                company_id=quotation.company_id,
                event_type="quotation_converted",
                title="Quotation Converted",
                message=f"Quotation {updated.document_number} has been converted to an invoice.",
                severity="success",
                entity_type="quotation",
                entity_id=updated.id
            )

        return updated

    def get_quotation_details(self, quotation_id: str) -> Quotation:
        """Fetch full quotation including rooms and items."""
        with self._repo._session.no_autoflush:
            quotation = self._repo.get_quotation_with_details(quotation_id)
            if not quotation:
                raise EntityNotFoundError("Quotation", quotation_id)

            self._attach_tax_breakdown(quotation)
            return quotation

    def add_room(self, quotation_id: str, name: str, description: str = "") -> QuotationRoom:
        """Add a room to a quotation."""
        quotation = self.get_quotation_details(quotation_id)

        sort_order = len(quotation.rooms)
        room = QuotationRoom(
            quotation_id=quotation_id,
            company_id=quotation.company_id,
            name=name,
            description=description,
            sort_order=sort_order
        )
        quotation.rooms.append(room)

        # Save updates via repo
        self._repo.update(quotation)
        return room

    def add_line_item(self, quotation_id: str, room_id: str, item_data: Dict[str, Any]) -> QuotationLineItem:
        """Add a material or labor line item to a specific room."""
        quotation = self.get_quotation_details(quotation_id)

        # Find the room
        target_room = next((r for r in quotation.rooms if r.id == room_id), None)
        if not target_room:
            raise EntityNotFoundError("Room", room_id)

        # Calculate financial fields for this item
        qty = float(item_data.get("quantity", 1.0))
        unit_cost = float(item_data.get("unit_cost", 0.0))
        markup = float(item_data.get("markup_percentage", 0.0))

        # Determine Unit Price based on Cost and Markup if not explicitly provided
        unit_price = float(item_data.get("unit_price", 0.0))
        if unit_price == 0.0 and unit_cost > 0:
            unit_price = unit_cost * (1 + (markup / 100))
            item_data["unit_price"] = unit_price

        total = qty * unit_price
        item_data["total"] = total

        item = QuotationLineItem(
            room_id=room_id,
            company_id=quotation.company_id,
            sort_order=len(target_room.line_items)
        )
        item.update_from_dict(item_data)

        target_room.line_items.append(item)

        # Recalculate quotation totals
        self._recalculate_totals(quotation)

        self._repo.update(quotation)
        return item

    def _recalculate_totals(self, quotation: Quotation) -> None:
        """Recalculate subtotal, taxes, and grand total."""
        subtotal = 0.0
        tax_total = 0.0

        for room in quotation.rooms:
            for item in room.line_items:
                # Recalculate line total just to be safe
                item.total = item.quantity * item.unit_price
                subtotal += item.total

                # Tax calculation (simplified)
                if item.tax_rate > 0:
                    tax_amount = item.total * (item.tax_rate / 100)
                    tax_total += tax_amount

        quotation.subtotal = subtotal
        quotation.tax_total = tax_total
        quotation.discount = 0.0

        from app.services.gst_service import GSTService
        total_before_round = subtotal + tax_total - quotation.discount
        rounded, diff = GSTService.round_off_amount(total_before_round)

        quotation.grand_total = rounded
        quotation.round_off = diff

    def _attach_tax_breakdown(self, quotation: Quotation) -> None:
        """Dynamically attach GST breakdown for canonical UI rendering."""
        from app.services.gst_service import GSTService
        from app.models.company import Company

        company = self._project_repo._session.query(Company).filter_by(id=quotation.company_id).first()
        customer = quotation.customer

        c_gstin = company.gstin if company else None
        cust_gstin = getattr(customer, "gstin", None) if customer else None

        is_inter = GSTService.is_inter_state_supply(c_gstin, cust_gstin)

        cgst_total = 0.0
        sgst_total = 0.0
        igst_total = 0.0

        for room in quotation.rooms:
            for item in room.line_items:
                if getattr(item, "tax_rate", 0) > 0:
                    gst = GSTService.calculate_gst(item.total, item.tax_rate, is_inter)
                    cgst_total += gst["cgst"]
                    sgst_total += gst["sgst"]
                    igst_total += gst["igst"]

        quotation.cgst_total = cgst_total
        quotation.sgst_total = sgst_total
        quotation.igst_total = igst_total

        # Round off is already calculated in _recalculate_totals.
        # But if we want to ensure consistency here too, we can recalculate:
        from app.services.gst_service import GSTService
        taxable_amount = (quotation.subtotal or 0.0) - (quotation.discount or 0.0)
        total_before_round = taxable_amount + cgst_total + sgst_total + igst_total
        rounded, diff = GSTService.round_off_amount(total_before_round)

        quotation.taxable_amount = taxable_amount
        # Note: Do not mutate quotation.grand_total here, as it is a mapped column
        # and would trigger an UPDATE in SQLAlchemy autoflush.
        # quotation.grand_total = rounded
        quotation.round_off = diff

    def _header_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        return {key: value for key, value in data.items() if key != "items"}

    def _replace_items(self, quotation: Quotation, items_data: list[dict[str, Any]]) -> None:
        room = QuotationRoom(
            id=str(uuid.uuid4()),
            company_id=quotation.company_id,
            name="Quotation Items",
            sort_order=0,
        )
        for index, item_data in enumerate(items_data):
            if not item_data.get("description") and not item_data.get("product_id") and not item_data.get("service_id"):
                continue
            qty = float(item_data.get("quantity") or 0)
            rate = float(item_data.get("unit_price") or item_data.get("rate") or 0)
            tax_rate = float(item_data.get("tax_rate") or 0)
            unit_cost = float(item_data.get("unit_cost") or 0.0)
            markup_percentage = float(item_data.get("markup_percentage") or 0.0)
            item = QuotationLineItem(
                id=str(uuid.uuid4()),
                company_id=quotation.company_id,
                sort_order=index,
                item_type=LineItemType.PRODUCT if item_data.get("product_id") else (LineItemType.SERVICE if item_data.get("service_id") else LineItemType.CUSTOM),
                product_id=item_data.get("product_id"),
                service_id=item_data.get("service_id"),
                description=item_data.get("description") or "Product",
                quantity=qty,
                unit=item_data.get("unit") or item_data.get("uom") or "Nos",
                unit_cost=unit_cost,
                markup_percentage=markup_percentage,
                unit_price=rate,
                tax_rate=tax_rate,
                total=qty * rate,
            )
            room.line_items.append(item)
        quotation.rooms.append(room)

    def _next_document_number(self, company_id: str, doc_date: Optional[date] = None) -> str:
        from app.models.company import Company
        from app.utils.document_number import (
            calculate_next_sequence,
            format_document_number,
            resolve_financial_years,
        )

        company = self._project_repo._session.query(Company).filter_by(id=company_id).first()
        prefix = company.quotation_prefix if company and company.quotation_prefix else "QTN"
        fmt_id = getattr(company, "quotation_number_format", None) or "PREFIX_SEQ_FY_SHORT"

        quotations = self._repo.get_quotations(company_id)
        existing_numbers = [q.document_number for q in quotations if q.document_number]

        fy_full, fy_short = resolve_financial_years(doc_date)
        next_seq = calculate_next_sequence(
            existing_numbers=existing_numbers,
            prefix=prefix,
            target_fy_full=fy_full,
            target_fy_short=fy_short,
        )

        return format_document_number(
            prefix=prefix,
            sequence=next_seq,
            format_id=fmt_id,
            doc_date=doc_date,
        )
