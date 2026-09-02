"""
ZenithX ERP — Quotation Service
"""

import logging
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

logger = logging.getLogger(__name__)

class QuotationService:
    """Business logic for Quotations, Estimates, and BOQ."""
    
    def __init__(self, repo: QuotationRepository, project_repo: BaseRepository[Project]):
        self._repo = repo
        self._project_repo = project_repo

    def create_quotation(self, company_id: str, data: Dict[str, Any]) -> Quotation:
        """Create a new Quotation/Estimate."""
        doc_number = data.get("document_number")
        if not doc_number:
            doc_number = self._next_document_number(company_id)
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
        return self._repo.create(quotation)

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
            company_id=company_id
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
        return self._repo.update(quotation)

    def export_pdf(self, quotation_id: str) -> str:
        quotation = self.get_quotation_details(quotation_id)
        path = AppConfig.get_instance().paths.documents_dir / "quotations" / f"Quotation_{quotation.document_number.replace('/', '_')}.pdf"
        path.parent.mkdir(parents=True, exist_ok=True)
        self._render_simple_pdf(quotation, path)
        return str(path)

    def get_quotation_details(self, quotation_id: str) -> Quotation:
        """Fetch full quotation including rooms and items."""
        quotation = self._repo.get_quotation_with_details(quotation_id)
        if not quotation:
            raise EntityNotFoundError("Quotation", quotation_id)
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
        quotation.grand_total = subtotal + tax_total

    def _header_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        return {key: value for key, value in data.items() if key != "items"}

    def _replace_items(self, quotation: Quotation, items_data: list[dict[str, Any]]) -> None:
        room = QuotationRoom(company_id=quotation.company_id, name="Quotation Items", sort_order=0)
        for index, item_data in enumerate(items_data):
            if not item_data.get("description") and not item_data.get("product_id") and not item_data.get("service_id"):
                continue
            qty = float(item_data.get("quantity") or 0)
            rate = float(item_data.get("unit_price") or item_data.get("rate") or 0)
            tax_rate = float(item_data.get("tax_rate") or 0)
            item = QuotationLineItem(
                company_id=quotation.company_id,
                sort_order=index,
                item_type=LineItemType.PRODUCT if item_data.get("product_id") else (LineItemType.SERVICE if item_data.get("service_id") else LineItemType.CUSTOM),
                product_id=item_data.get("product_id"),
                service_id=item_data.get("service_id"),
                description=item_data.get("description") or "Product",
                quantity=qty,
                unit=item_data.get("unit") or item_data.get("uom") or "Nos",
                unit_price=rate,
                tax_rate=tax_rate,
                total=qty * rate,
            )
            room.line_items.append(item)
        quotation.rooms.append(room)

    def _next_document_number(self, company_id: str) -> str:
        from app.models.company import Company
        company = self._project_repo._session.query(Company).filter_by(id=company_id).first()
        prefix = company.quotation_prefix if company and company.quotation_prefix else "QTN"
        return f"{prefix}/{date.today().year}/{len(self._repo.get_quotations(company_id)) + 1:04d}"

    def _render_simple_pdf(self, quotation: Quotation, path: Path) -> None:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas

        pdf = canvas.Canvas(str(path), pagesize=A4)
        width, height = A4
        y = height - 48
        pdf.setFillColor(colors.HexColor("#111111"))
        pdf.setFont("Times-Bold", 24)
        pdf.drawCentredString(width / 2, y, "Quotation")
        y -= 36
        pdf.setFont("Times-Roman", 11)
        pdf.drawString(42, y, f"Quotation No: {quotation.document_number}")
        pdf.drawRightString(width - 42, y, f"Date: {quotation.document_date.strftime('%d/%m/%Y') if quotation.document_date else '-'}")
        y -= 20
        pdf.drawString(42, y, f"Customer: {quotation.customer.name if quotation.customer else '-'}")
        y -= 28
        headers = ["Sl No", "Description", "UOM", "Qty", "HSN/SAC", "Rate", "GST", "Amount"]
        widths = [34, 190, 50, 44, 70, 70, 44, 78]
        x = 36
        pdf.setFillColor(colors.HexColor("#F3E7DA"))
        pdf.rect(x, y - 24, sum(widths), 24, stroke=1, fill=1)
        pdf.setFillColor(colors.HexColor("#111111"))
        cursor = x
        for header, col_w in zip(headers, widths):
            pdf.drawString(cursor + 4, y - 16, header)
            cursor += col_w
        y -= 24
        idx = 1
        for room in quotation.rooms:
            for line in room.line_items:
                amount = float(line.total or 0) + float(line.total or 0) * float(line.tax_rate or 0) / 100
                values = [idx, line.description, line.unit, f"{line.quantity:g}", "-", f"Rs {line.unit_price:,.2f}", f"{line.tax_rate:g}%", f"Rs {amount:,.2f}"]
                cursor = x
                row_h = 24
                pdf.rect(x, y - row_h, sum(widths), row_h, stroke=1, fill=0)
                for value, col_w in zip(values, widths):
                    pdf.drawString(cursor + 4, y - 16, str(value)[:32])
                    cursor += col_w
                y -= row_h
                idx += 1
                if y < 90:
                    pdf.showPage()
                    y = height - 48
        pdf.setFont("Times-Bold", 12)
        pdf.drawRightString(width - 42, y - 24, f"Grand Total: Rs {quotation.grand_total:,.2f}")
        pdf.showPage()
        pdf.save()
