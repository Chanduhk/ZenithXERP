"""
ZenithX ERP - Professional invoice PDF generation.

The renderer recreates the approved invoice design programmatically:
premium cream palette, right-aligned logo, centered
invoice title, bordered item table, final-page totals/payment/signature/footer,
and automatic multi-page continuation.
"""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from app.config.app_config import AppConfig
from app.models.company import Company
from app.models.customer import Customer
from app.models.invoice import Invoice
from dataclasses import dataclass

@dataclass
class PDFService:
    """Generate commercial PDF documents."""

    def __init__(self):
        self.config = AppConfig.get_instance()
        self.output_dir = self.config.paths.documents_dir / "invoices"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.vendor_bill_dir = self.config.paths.documents_dir / "vendor_bills"
        self.vendor_bill_dir.mkdir(parents=True, exist_ok=True)
        self.payment_dir = self.config.paths.documents_dir / "payments"
        self.payment_dir.mkdir(parents=True, exist_ok=True)

    def generate_vendor_bill_pdf(self, bill, company: Company) -> str:
        """Generate a clean, professional vendor bill PDF and return its path."""
        filename = f"VendorBill_{bill.bill_number.replace('/', '_')}.pdf"
        filepath = self.vendor_bill_dir / filename
        renderer = _VendorBillPDFRenderer(filepath, bill, company)
        renderer.render()
        return str(filepath)

    def generate_invoice_pdf(self, invoice, company: Company) -> str:
        """Generate a professional invoice PDF and return its path."""
        filename = f"Invoice_{invoice.invoice_number.replace('/', '_')}.pdf"
        filepath = self.output_dir / filename
        renderer = _InvoicePDFRenderer(filepath, invoice, company)
        renderer.render()
        return str(filepath)

    def generate_quotation_pdf(self, quotation, company: Company) -> str:
        """Generate a professional quotation PDF and return its path."""
        filename = f"Quotation_{quotation.document_number.replace('/', '_')}.pdf"
        filepath = self.output_dir / filename
        renderer = _QuotationPDFRenderer(filepath, quotation, company)
        renderer.render()
        return str(filepath)

    def generate_vendor_return_pdf(self, return_record, company: Company) -> str:
        """Generate a clean, professional vendor return PDF and return its path."""
        filename = f"VendorReturn_{return_record.return_number.replace('/', '_')}.pdf"
        filepath = self.vendor_bill_dir / filename
        renderer = _VendorReturnPDFRenderer(filepath, return_record, company)
        renderer.render()
        return str(filepath)

    def generate_sales_return_pdf(self, return_record, company: Company) -> str:
        """Generate a clean, professional sales return PDF and return its path."""
        filename = f"SalesReturn_{return_record.return_number.replace('/', '_')}.pdf"
        filepath = filepath if filepath else str(self.output_dir / filename)
        renderer = _SalesReturnPDFRenderer(filepath, return_record, company)
        renderer.render()
        return str(filepath)

    def generate_payment_history_pdf(self, company: Any, entity_title: str, entity_details: list[tuple[str, str]], payments: list[dict]) -> str:
        """Generate a clean, professional Payment History PDF and return its path."""
        from datetime import datetime
        filename = f"PaymentHistory_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = self.payment_dir / filename
        renderer = _PaymentHistoryPDFRenderer(filepath, company, entity_title, entity_details, payments)
        renderer.render()
        return str(filepath)

    def generate_report_pdf(self, company: Any, report_title: str, headers: list[str], keys: list[str], widths: list[int], rows: list[dict]) -> str:
        """Generate a clean, professional Business Report PDF and return its path."""
        from datetime import datetime
        clean_title = report_title.split(" (")[0].replace(" ", "_").replace("/", "_")
        filename = f"Report_{clean_title}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = filepath if filepath else str(self.output_dir / filename)
        renderer = _ReportPDFRenderer(filepath, company, report_title, headers, keys, widths, rows)
        renderer.render()
        return str(filepath)


class _InvoicePDFRenderer:
    def __init__(self, filepath: Path, invoice, company: Company):
        self.filepath = filepath
        self.invoice = invoice
        self.company = company
        self.customer = invoice.customer
        self.s = getattr(company, "settings", None)
        if self.s:
            self.s = getattr(self.s, "pdf", None)
        # Ensure we have default settings if missing
        if not self.s:
            class DummySettings:
                def __getattr__(self, item):
                    return None
            self.s = DummySettings()
            self.s.header_color = getattr(company, "accent_color", "#333333") or "#333333"
            self.s.primary_color = getattr(company, "accent_color", "#333333") or "#333333"
            self.s.accent_color = getattr(company, "accent_color", "#333333") or "#333333"
            self.s.cream_color = "#F9F9F9"
            self.s.border_color = "#DDDDDD"
            self.s.table_header_color = "#EEEEEE"
            self.s.company_font_size = 20
            self.s.title_font_size = 16
            self.s.table_font_size = 10
            self.s.enable_logo = False
            self.s.logo_width = 100
            self.s.logo_height = 50
            self.s.header_height = 100
            self.s.footer_height = 50
            self.s.enable_signature = False
            self.s.enable_footer = False
            self.s.enable_qr = False
            self.s.enable_page_numbers = True
            self.s.terms_and_conditions = ""
            self.s.row_height = 20
            self.s.invoice_title = ""
            self.s.footer_text = ""
            self.s.signature_label = "Authorized Signatory"
            self.s.bank_details = None
            self.s.enable_terms = False

        self.width, self.height = A4
        self.c = canvas.Canvas(str(filepath), pagesize=A4)
        self.margin = int(self.s.margin) if hasattr(self.s, 'margin') and self.s.margin else 40
        self.left = self.margin
        self.right = self.width - self.margin
        self.content_width = self.right - self.left
        self.top = self.height - self.margin
        self.bottom = self.margin

        # Prepare rows
        self.rows = []
        for item in invoice.items:
            self.rows.append({
                "sl": str(item.sort_order + 1),
                "description": item.description,
                "uom": item.unit,
                "qty": str(item.quantity),
                "hsn": getattr(item, 'hsn_code', ''),
                "rate": self._money(item.rate),
                "gst": f"{item.tax_rate}%",
                "amount": self._money(getattr(item, "total_amount", getattr(item, "total", 0.0)))
            })

    def render(self) -> None:
        pages = self._paginate()
        total_pages = len(pages)
        for i, page_rows in enumerate(pages):
            self._draw_background()
            y = self._draw_header(i + 1, total_pages)
            if i == 0:
                y = self._draw_title(y)
                y = self._draw_party_details(y)
            y = self._draw_table(y, page_rows, i + 1)
            if i == total_pages - 1:
                self._draw_final_sections(y)
            self._draw_page_number(i + 1, total_pages)
            self.c.showPage()
        self.c.save()

    def _paginate(self) -> list[list[dict[str, Any]]]:
        header_y = self.top - self._header_height() - 54 - 116
        table_header = 30
        qr_terms_reserved = self._qr_terms_height()
        signature_reserved = 136 if self.s.enable_signature else 0
        footer_reserved = (max(float(self.s.footer_height), 42) + 20) if self.s.enable_footer else 0
        final_reserved = 250 + qr_terms_reserved + signature_reserved + footer_reserved
        normal_limit = max(60, header_y - self.bottom - table_header)
        raw_final_limit = header_y - self.bottom - table_header - final_reserved
        final_limit = max(0, raw_final_limit)

        def take_rows(source: list[dict[str, Any]], limit: float) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
            used = 0.0
            selected: list[dict[str, Any]] = []
            for row in source:
                row_h = self._row_height(row)
                if selected and used + row_h > limit:
                    break
                selected.append(row)
                used += row_h
            return selected or source[:1], source[len(selected or source[:1]):]

        total_height = sum(self._row_height(row) for row in self.rows)
        min_row_height = min((self._row_height(row) for row in self.rows), default=float(self.s.row_height))
        if raw_final_limit < min_row_height:
            pages: list[list[dict[str, Any]]] = []
            remaining = list(self.rows)
            while remaining:
                page_rows, remaining = take_rows(remaining, normal_limit)
                pages.append(page_rows)
            pages.append([])
            return pages
        if total_height <= final_limit:
            return [self.rows]
        pages: list[list[dict[str, Any]]] = []
        remaining = list(self.rows)
        while remaining and sum(self._row_height(row) for row in remaining) > final_limit:
            page_rows, next_remaining = take_rows(remaining, normal_limit)
            if not next_remaining and page_rows:
                final_rows = [page_rows.pop()]
                if page_rows:
                    pages.append(page_rows)
                pages.append(final_rows)
                return pages
            pages.append(page_rows)
            remaining = next_remaining
        if remaining:
            pages.append(remaining)
        return pages

    def _draw_background(self) -> None:
        self.c.setFillColor(colors.HexColor(self.s.cream_color))
        self.c.rect(0, 0, self.width, self.height, stroke=0, fill=1)

    def _draw_header(self, page_index: int, total_pages: int) -> float:
        y = self.top
        header_h = self._header_height()
        self.c.setFillColor(colors.HexColor(self.s.header_color))
        self.c.rect(0, y - header_h, self.width, header_h, stroke=0, fill=1)

        self.c.setFillColor(colors.HexColor(self.s.primary_color))
        self.c.setFont("Times-Roman", self.s.company_font_size)
        lines = self._company_header_lines()
        text_y = y - 22
        for idx, line in enumerate(lines[:8]):
            self.c.setFont("Times-Roman", self.s.company_font_size if idx == 0 else 13)
            self.c.drawString(self.left + 10, text_y, line)
            text_y -= 14 if idx else 17

        if self.s.enable_logo:
            logo_path = self.s.logo_path or (self.company.logo_path or "")
            self._draw_image_or_wordmark(logo_path, self.right - self.s.logo_width - 14, y - self.s.logo_height - 8, self.s.logo_width, self.s.logo_height)

        y -= header_h
        return y

    def _draw_title(self, y: float) -> float:
        title = self._document_title()
        band_h = 54
        self.c.setFillColor(colors.HexColor(self.s.cream_color))
        self.c.rect(0, y - band_h, self.width, band_h, stroke=0, fill=1)
        self.c.setStrokeColor(colors.HexColor(self.s.border_color))
        self.c.line(0, y - band_h, self.width, y - band_h)
        self.c.setFillColor(colors.HexColor(self.s.primary_color))
        self.c.setFont("Times-Bold", self.s.title_font_size)
        self.c.drawCentredString(self.width / 2, y - 36, title)
        return y - band_h - 24

    def _draw_party_details(self, y: float) -> float:
        self.c.setFillColor(colors.HexColor(self.s.primary_color))
        self.c.setFont("Times-Bold", 12)
        self.c.drawString(self.left + 14, y - 12, "Customer:")

        self.c.setFont("Times-Bold", 12)
        self.c.drawString(self.left + 14, y - 32, self.customer.name or "Customer")
        self.c.setFont("Times-Roman", 11)
        line_y = y - 52
        for line in self._customer_lines():
            self.c.drawString(self.left + 14, line_y, line)
            line_y -= 18

        info_x = self.left + self.content_width * 0.64
        self.c.setFont("Times-Roman", 11)
        details = [
            ("Invoice No", self.invoice.invoice_number),
            ("Date", self._date(self.invoice.invoice_date)),
            ("Due", self._date(self.invoice.due_date)),
        ]
        if self.s.copy_label:
            details.append(("Copy", self.s.copy_label))
        detail_y = y - 18
        for label, value in details:
            self.c.drawString(info_x, detail_y, f"{label}: {value or '-'}")
            detail_y -= 22
        return y - 118

    def _draw_table(self, y: float, rows: list[dict[str, Any]], page_index: int) -> float:
        columns = [
            ("sl", "Sl No.", 44, "CENTER"),
            ("description", "Description", 222, "LEFT"),
            ("uom", "UOM", 56, "CENTER"),
            ("qty", "Qty", 54, "CENTER"),
            ("hsn", "HSN/SAC", 74, "CENTER"),
            ("rate", "Rate", 72, "RIGHT"),
            ("gst", "GST", 50, "RIGHT"),
            ("amount", "Amount", 72, "RIGHT"),
        ]
        scale = self.content_width / sum(col[2] for col in columns)
        widths = [col[2] * scale for col in columns]
        x = self.left + 10
        header_h = 30
        self._round_rect(x, y - header_h, self.content_width - 20, header_h, self.s.table_header_color, self.s.border_color)
        self.c.setFillColor(colors.HexColor(self.s.primary_color))
        self.c.setFont("Times-Roman", self.s.table_font_size + 1)
        cursor_x = x
        for (key, title, _w, align), width in zip(columns, widths):
            self._draw_cell_text(title, cursor_x, y - 20, width, align)
            self.c.line(cursor_x, y, cursor_x, y - header_h)
            cursor_x += width
        self.c.line(x + self.content_width - 20, y, x + self.content_width - 20, y - header_h)
        y -= header_h
        self.c.setStrokeColor(colors.HexColor(self.s.border_color))
        self.c.setFont("Times-Roman", self.s.table_font_size)
        for row in rows:
            cursor_x = x
            row_h = self._row_height(row)
            self.c.setFillColor(colors.HexColor("#FFFDF9"))
            self.c.rect(x, y - row_h, self.content_width - 20, row_h, stroke=1, fill=0)
            self.c.setFillColor(colors.HexColor(self.s.primary_color))
            for (key, _title, _w, align), width in zip(columns, widths):
                value = row.get(key, "")
                if key == "description":
                    self._draw_wrapped_cell_text(str(value), cursor_x, y - 14, width, row_h)
                else:
                    self._draw_cell_text(str(value), cursor_x, y - 18, width, align)
                self.c.line(cursor_x, y, cursor_x, y - row_h)
                cursor_x += width
            self.c.line(x + self.content_width - 20, y, x + self.content_width - 20, y - row_h)
            y -= row_h
        return y - 14

    def _draw_final_sections(self, y: float) -> float:
        totals_top = y
        left_x = self.left + 10
        right_x = self.left + self.content_width * 0.56
        y_left = totals_top
        y_right = totals_top

        y_left = self._draw_payment_details(left_x, y_left, self.content_width * 0.42)
        if self.s.enable_signature:
            y_left = self._draw_signature(left_x, y_left - 12, self.content_width * 0.42)
        y_right = self._draw_totals(right_x, y_right, self.content_width * 0.40)
        y = min(y_left, y_right) - 12
        footer_top = self.bottom + (self._footer_height() + 14 if self.s.enable_footer else 0)
        thank_you_reserved = 40
        qr_terms_reserved = self._qr_terms_height()
        if qr_terms_reserved and y - qr_terms_reserved < footer_top + thank_you_reserved:
            y = footer_top + thank_you_reserved + qr_terms_reserved
        y = self._draw_qr_and_terms(y)
        if y < footer_top + 40:
            y = footer_top + 40
        y = self._draw_thank_you(y)
        if self.s.enable_footer:
            self._draw_footer()
        return y

    def _draw_payment_details(self, x: float, y: float, width: float) -> float:
        payment = self._latest_payment()
        lines = [
            ("Payment Status", self._payment_status()),
            ("Amount Paid", self._money(self.invoice.amount_paid)),
            ("Balance Amount", self._money(self.invoice.balance_due)),
            ("Payment Date", self._date(getattr(payment, "payment_date", None)) if payment else "-"),
            ("Payment Method", self._payment_method(payment) if payment else "-"),
            ("Reference No.", getattr(payment, "reference_number", None) or "-"),
        ]
        remarks = getattr(payment, "remarks", None) or getattr(payment, "notes", None) if payment else None
        if remarks:
            lines.append(("Remarks", remarks))
        box_h = 34 + len(lines) * 14
        self._round_rect(x, y - box_h, width, box_h, "#FBF6EF", self.s.border_color)
        self.c.setFillColor(colors.HexColor(self.s.primary_color))
        self.c.setFont("Times-Bold", 11)
        self.c.drawString(x + 10, y - 16, "Payment Details")
        self.c.setFont("Times-Roman", 9)
        line_y = y - 34
        for label, value in lines:
            self.c.drawString(x + 10, line_y, label)
            self.c.drawString(x + 92, line_y, ":")
            self.c.drawString(x + 104, line_y, str(value)[:42])
            line_y -= 14
        return y - box_h

    def _draw_signature(self, x: float, y: float, width: float) -> float:
        box_h = 126
        self._round_rect(x, y - box_h, width, box_h, "#F8EFE5", self.s.border_color)
        self.c.setFillColor(colors.HexColor(self.s.primary_color))
        self.c.setFont("Times-Bold", 11)
        self.c.drawString(x + 10, y - 18, "Signature")
        if self.s.signature_path and Path(self.s.signature_path).exists():
            self._draw_image_fit(self.s.signature_path, x + 18, y - 86, width - 76, 56, cover=False)
        else:
            self.c.setStrokeColor(colors.HexColor("#888888"))
            self.c.line(x + 18, y - 82, x + width - 78, y - 82)
        self.c.setFont("Times-Roman", 9)
        self.c.setFillColor(colors.HexColor(self.s.primary_color))
        self.c.drawString(x + 18, y - 104, "Authorized Signatory")
        if self.s.seal_path and Path(self.s.seal_path).exists():
            self._draw_image_fit(self.s.seal_path, x + width - 72, y - 98, 56, 56, cover=False)
        return y - box_h

    def _draw_qr_and_terms(self, y: float) -> float:
        if not self.s.enable_qr and not self.s.enable_terms:
            return y
        left_x = self.left + 10
        gap = 16
        qr_size = float(self.s.qr_size or 72)
        terms_lines = self._terms_lines()
        terms_h = 34 + len(terms_lines) * 12 if self.s.enable_terms else 0
        row_h = max(qr_size + 20 if self.s.enable_qr else 0, terms_h)
        if self.s.enable_qr:
            self._round_rect(left_x, y - row_h, qr_size + 20, row_h, "#FBF6EF", self.s.border_color)
            self._draw_qr(left_x + 10, y - qr_size - 10, qr_size, self._latest_payment())
        if self.s.enable_terms:
            terms_x = left_x + (qr_size + 20 + gap if self.s.enable_qr else 0)
            terms_w = self.content_width - 20 - (terms_x - left_x)
            self._round_rect(terms_x, y - row_h, terms_w, row_h, "#FBF6EF", self.s.border_color)
            self.c.setFillColor(colors.HexColor(self.s.primary_color))
            self.c.setFont("Times-Bold", 10)
            self.c.drawString(terms_x + 10, y - 16, "Terms & Conditions")
            self.c.setFont("Times-Roman", 8)
            line_y = y - 32
            for line in terms_lines:
                self.c.drawString(terms_x + 10, line_y, line[:115])
                line_y -= 12
        return y - row_h - 14

    def _qr_terms_height(self) -> float:
        if not self.s.enable_qr and not self.s.enable_terms:
            return 0.0
        qr_size = float(self.s.qr_size or 72)
        terms_h = 34 + len(self._terms_lines()) * 12 if self.s.enable_terms else 0
        return max(qr_size + 20 if self.s.enable_qr else 0, terms_h) + 14

    def _terms_lines(self) -> list[str]:
        lines: list[str] = []
        for raw in (self.s.terms_text or "").splitlines():
            lines.extend(self._wrap_text(raw.strip(), 95))
        return [line for line in lines if line.strip()] or []

    def _draw_totals(self, x: float, y: float, width: float) -> float:
        tax_total = float(self.invoice.cgst_total or 0) + float(self.invoice.sgst_total or 0) + float(self.invoice.igst_total or 0) + float(self.invoice.cess_total or 0)
        rows = [
            ("Subtotal", self.invoice.subtotal),
            ("Taxable Amount", self.invoice.subtotal),
            ("CGST", self.invoice.cgst_total),
            ("SGST", self.invoice.sgst_total),
            ("IGST", self.invoice.igst_total),
            ("Round Off", self.invoice.round_off),
            ("Tax", tax_total),
        ]
        row_h = 18
        amount_words_h = 48 if self.s.enable_amount_words else 0
        box_h = row_h * (len(rows) + 1) + amount_words_h + 12
        self._round_rect(x, y - box_h, width, box_h, "#FBF6EF", self.s.border_color)
        self.c.setStrokeColor(colors.HexColor(self.s.border_color))
        self.c.setFillColor(colors.HexColor(self.s.primary_color))
        line_y = y - 8
        self.c.setFont("Times-Roman", 10)
        for label, value in rows:
            self.c.setFillColor(colors.HexColor(self.s.primary_color))
            self.c.drawString(x + 12, line_y - 10, label)
            self.c.drawRightString(x + width - 12, line_y - 10, self._money(value))
            self.c.line(x, line_y - row_h, x + width, line_y - row_h)
            line_y -= row_h
        self.c.setStrokeColor(colors.HexColor(self.s.accent_color))
        self.c.setLineWidth(1.4)
        self.c.line(x, line_y, x + width, line_y)
        self.c.setLineWidth(1)
        self.c.setFillColor(colors.HexColor(self.s.primary_color))
        self.c.setFont("Times-Bold", 13)
        self.c.drawString(x + 12, line_y - 13, "Grand Total")
        self.c.drawRightString(x + width - 12, line_y - 13, self._money(self.invoice.grand_total))
        line_y -= row_h
        if self.s.enable_amount_words:
            self.c.setStrokeColor(colors.HexColor(self.s.border_color))
            self.c.line(x, line_y, x + width, line_y)
            self.c.setFillColor(colors.HexColor(self.s.primary_color))
            self.c.setFont("Times-Bold", 9)
            self.c.drawString(x + 12, line_y - 15, "Amount in Words:")
            self.c.setFont("Times-Roman", 9)
            words = (self.invoice.amount_in_words or "").title()
            self.c.drawString(x + 12, line_y - 31, words[:72])
        return y - box_h

    def _draw_thank_you(self, y: float) -> float:
        text = getattr(self.s, 'thank_you_message', None) or "Thank you for your business!"
        text_width = min(self.content_width - 100, self.c.stringWidth(text, "Times-Roman", 10) + 36)
        x = (self.width - text_width) / 2
        self._round_rect(x, y - 24, text_width, 24, "#F8EFE5", self.s.border_color)
        self.c.setFont("Times-Roman", 10)
        self.c.setFillColor(colors.HexColor(self.s.primary_color))
        self.c.drawCentredString(self.width / 2, y - 16, text)
        return y - 34

    def _item_rows(self) -> list[dict[str, Any]]:
        rows = []
        for idx, item in enumerate(self.invoice.items, 1):
            rows.append({
                "sl": idx,
                "description": item.description,
                "hsn": item.hsn_code or item.sac_code or "-",
                "qty": f"{float(item.quantity or 0):g}",
                "uom": item.unit or "-",
                "rate": self._money(item.rate),
                "gst": f"{float(item.tax_rate or 0):g}%",
                "amount": self._money(item.total),
            })
        return rows or [{"sl": 1, "description": "No items", "uom": "-", "qty": "0", "hsn": "-", "rate": self._money(0), "gst": "0%", "amount": self._money(0)}]

    def _draw_footer(self) -> None:
        details = [
            ("phone", self.s.footer_phone or self.company.phone or "+91 80 1234 5678"),
            ("email", self.s.footer_email or self.company.email or "support@zenithxerp.com"),
            ("web", self.s.footer_website or self.company.website or "www.zenithxerp.com"),
            ("loc", self.s.footer_address or self._short_address()),
        ]
        wrapped = [self._wrap_text(value, 34) for _kind, value in details]
        h = self._footer_height(wrapped)
        y = self.bottom + h + 14
        x = self.left + 8
        w = self.content_width - 16
        self._round_rect(x, y - h, w, h, self.s.footer_color, self.s.border_color)
        col_w = w / 4
        icon_y = y - 25
        details = [
            ("PHONE", chr(40), wrapped[0]),
            ("EMAIL", chr(9993), wrapped[1]),
            ("WEB", chr(9678), wrapped[2]),
            ("LOC", chr(9679), wrapped[3]),
        ]
        for idx, (_kind, icon, lines) in enumerate(details):
            cx = x + idx * col_w + 18
            self.c.setFillColor(colors.HexColor(self.s.accent_color))
            self.c.setFont("Times-Bold", 14)
            self.c.drawString(cx, icon_y, icon)
            self.c.setFillColor(colors.HexColor(self.s.footer_text_color))
            self.c.setFont("Times-Roman", 9)
            text_x = cx + 20
            text_y = icon_y + 2
            for line in lines[:3]:
                self.c.drawString(text_x, text_y, line[:38])
                text_y -= 10

    def _footer_height(self, wrapped: list[list[str]] | None = None) -> float:
        if wrapped is None:
            details = [
                self.s.footer_phone or self.company.phone or "+91 80 1234 5678",
                self.s.footer_email or self.company.email or "support@zenithxerp.com",
                self.s.footer_website or self.company.website or "www.zenithxerp.com",
                self.s.footer_address or self._short_address(),
            ]
            wrapped = [self._wrap_text(value, 34) for value in details]
        max_lines = max(1, max(len(lines) for lines in wrapped))
        compact_default = min(float(self.s.footer_height or 50), 50)
        return max(compact_default, 42 + (max_lines - 1) * 10)

    def _draw_page_number(self, page_index: int, total_pages: int) -> None:
        if not self.s.enable_page_numbers or total_pages <= 1:
            return
        self.c.setFont("Times-Roman", 8)
        self.c.setFillColor(colors.HexColor(self.s.primary_color))
        self.c.drawCentredString(self.width / 2, 8, str(page_index))

    def _document_title(self) -> str:
        if self.s.invoice_title:
            return self.s.invoice_title
        if self.invoice.invoice_type:
            return str(self.invoice.invoice_type.value).replace("_", " ").title()
        return "Tax Invoice"

    def _header_height(self) -> float:
        line_count = len(self._company_header_lines())
        return max(float(self.s.header_height), 24 + line_count * 14)

    def _company_header_lines(self) -> list[str]:
        lines = [self.company.name or "Company Name"]
        lines.extend(self._wrap_text(self._company_address(), 56))
        if self.company.phone:
            lines.append(f"Phone: {self.company.phone}")
        if self.company.email:
            lines.append(f"Email: {self.company.email}")
        if self.company.website:
            lines.append(f"Website: {self.company.website}")
        if self.company.gstin:
            lines.append(f"GSTIN: {self.company.gstin}")
        return lines[:8]

    def _company_address(self) -> str:
        parts = [self.company.address_line1, self.company.address_line2, self.company.city, self.company.state, self.company.pincode, self.company.country]
        return ", ".join(str(part) for part in parts if part) or "Address not set"

    def _short_address(self) -> str:
        parts = [self.company.city, self.company.state, self.company.country]
        return ", ".join(str(part) for part in parts if part) or self._company_address()

    def _customer_lines(self) -> list[str]:
        lines = [*self._wrap_text(self._customer_address(), 52)]
        contact = self.customer.mobile or self.customer.phone
        if contact:
            lines.append(contact)
        if self.customer.email:
            lines.append(self.customer.email)
        if self.customer.gstin:
            lines.append(f"GSTIN: {self.customer.gstin}")
        return lines[:5]

    def _customer_address(self) -> str:
        parts = [self.customer.billing_address_line1, self.customer.billing_address_line2, self.customer.billing_city, self.customer.billing_state, self.customer.billing_pincode, self.customer.billing_country]
        return ", ".join(str(part) for part in parts if part) or "Address not set"

    def _latest_payment(self):
        payments = [payment for payment in getattr(self.invoice, "payments", []) if not getattr(payment, "is_deleted", False)]
        return sorted(payments, key=lambda payment: payment.payment_date or self.invoice.invoice_date)[-1] if payments else None

    def _payment_status(self) -> str:
        value = getattr(self.invoice.status, "value", str(self.invoice.status))
        return value.replace("_", " ").title()

    def _payment_method(self, payment) -> str:
        method = getattr(payment, "payment_method", "")
        value = getattr(method, "value", str(method))
        return value.replace("_", " ").title()

    def _draw_qr(self, x: float, y: float, size: float, payment) -> None:
        if self.s.qr_path and Path(self.s.qr_path).exists():
            self._draw_image_fit(self.s.qr_path, x, y, size, size, cover=False)
            return
        if not self.company.upi_id:
            return
        payload = f"upi://pay?pa={self.company.upi_id}&pn={self.company.name}&am={float(self.invoice.balance_due or 0):.2f}&cu=INR&tn=Invoice%20{self.invoice.invoice_number}"
        widget = QrCodeWidget(payload)
        bounds = widget.getBounds()
        drawing = Drawing(size, size, transform=[size / (bounds[2] - bounds[0]), 0, 0, size / (bounds[3] - bounds[1]), 0, 0])
        drawing.add(widget)
        drawing.drawOn(self.c, x, y)

    def _qr_position(self, x: float, y: float, width: float, height: float) -> tuple[float, float]:
        size = float(self.s.qr_size or 72)
        if self.s.qr_position == "payment_left":
            return x + 10, y + 10
        if self.s.qr_position == "signature_right":
            return x + width - size - 10, y + 10
        return x + width - size - 10, y + max(10, (height - size) / 2)

    def _draw_image_or_wordmark(self, path: str, x: float, y: float, w: float, h: float) -> None:
        if path and Path(path).exists():
            self._draw_image_fit(path, x, y, w, h, cover=False)
            return
        self.c.setFillColor(colors.HexColor("#3C7A22"))
        self.c.setFont("Times-BoldItalic", 34)
        self.c.drawCentredString(x + w / 2, y + h / 2 - 4, "ZenithX ERP")
        self.c.setFillColor(colors.HexColor(self.s.primary_color))
        self.c.setFont("Times-Bold", 8)
        self.c.drawCentredString(x + w / 2, y + h / 2 - 24, "ERP SOFTWARE")

    def _draw_image_fit(self, path: str, x: float, y: float, w: float, h: float, cover: bool) -> None:
        try:
            image = ImageReader(path)
            iw, ih = image.getSize()
            scale = max(w / iw, h / ih) if cover else min(w / iw, h / ih)
            draw_w, draw_h = iw * scale, ih * scale
            dx, dy = x + (w - draw_w) / 2, y + (h - draw_h) / 2
            self.c.drawImage(image, dx, dy, draw_w, draw_h, preserveAspectRatio=True, mask="auto")
        except Exception:
            return

    def _round_rect(self, x: float, y: float, w: float, h: float, fill: str, stroke: str) -> None:
        self.c.setFillColor(colors.HexColor(fill))
        self.c.setStrokeColor(colors.HexColor(stroke))
        self.c.roundRect(x, y, w, h, 4, stroke=1, fill=1)

    def _draw_cell_text(self, text: str, x: float, y: float, width: float, align: str) -> None:
        safe = text[: max(4, int(width / 4.6))]
        pad = 7
        if align == "RIGHT":
            self.c.drawRightString(x + width - pad, y, safe)
        elif align == "CENTER":
            self.c.drawCentredString(x + width / 2, y, safe)
        else:
            self.c.drawString(x + pad, y, safe)

    def _draw_wrapped_cell_text(self, text: str, x: float, y: float, width: float, row_h: float) -> None:
        pad = 7
        lines = self._wrap_text(text, max(18, int(width / 4.8)))[: max(1, int(row_h // 11))]
        line_y = y
        for line in lines:
            self.c.drawString(x + pad, line_y, line[:70])
            line_y -= 11

    def _row_height(self, row: dict[str, Any]) -> float:
        description = str(row.get("description", ""))
        desc_lines = max(1, len(self._wrap_text(description, 34)))
        return max(float(self.s.row_height), 14 + desc_lines * 11)

    def _wrap_text(self, text: str, length: int) -> list[str]:
        words = str(text or "").split()
        lines: list[str] = []
        current = ""
        for word in words:
            if len(word) > length:
                if current:
                    lines.append(current)
                    current = ""
                while len(word) > length:
                    lines.append(word[:length])
                    word = word[length:]
            candidate = f"{current} {word}".strip()
            if len(candidate) > length and current:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        return lines or [""]



    @staticmethod
    def _date(value) -> str:
        return value.strftime("%d/%m/%Y") if value else "-"

    def _money(self, value) -> str:
        amount = float(value or 0)
        symbol = self.company.currency_symbol if hasattr(self.company, 'currency_symbol') and self.company.currency_symbol else "₹"
        return f"{symbol} {amount:,.2f}"


class _QuotationPDFRenderer(_InvoicePDFRenderer):
    def __init__(self, filepath: Path, quotation, company: Company):
        # Create a proxy or adapt quotation so it behaves like invoice
        class QuotationAsInvoice:
            def __init__(self, q):
                self.q = q
                self.customer = q.customer
                self.invoice_number = q.document_number
                self.invoice_date = q.document_date
                self.due_date = q.valid_until
                self.subtotal = q.subtotal
                self.cgst_total = 0.0
                self.sgst_total = 0.0
                self.igst_total = 0.0
                self.cess_total = 0.0
                self.round_off = 0.0
                self.tax_total = q.tax_total
                self.grand_total = q.grand_total
                self.payments = []
                self.amount_paid = 0.0
                self.balance_due = q.grand_total
                self.status = q.status
                self.invoice_type = None

                # Flatten items
                self.items = []
                sort_order = 0
                for room in q.rooms:
                    for line in room.line_items:
                        class FakeItem:
                            def __init__(self, l, order):
                                self.sort_order = order
                                self.description = f"{room.name}: {l.description}" if room.name != "Default Room" else l.description
                                self.unit = l.unit or "Nos"
                                self.quantity = l.quantity
                                self.hsn_code = ""
                                self.rate = l.unit_price
                                self.tax_rate = l.tax_rate or 0.0
                                self.total_amount = l.total
                        self.items.append(FakeItem(line, sort_order))
                        sort_order += 1

            def __getattr__(self, attr):
                return getattr(self.q, attr)

        super().__init__(filepath, QuotationAsInvoice(quotation), company)

    def _document_title(self) -> str:
        return "Quotation / Estimate"



class _VendorBillPDFRenderer:
    """Simple, professional vendor bill PDF ΓÇö clean layout matching top ERP bills."""

    HEADER_BG = colors.HexColor("#1A2B4A")
    HEADER_TEXT = colors.white
    TABLE_HEADER_BG = colors.HexColor("#34495E")
    TABLE_ALT_ROW = colors.HexColor("#F4F6F9")
    ACCENT = colors.HexColor("#2C7BE5")
    BORDER = colors.HexColor("#DEE2E6")
    TEXT_PRIMARY = colors.HexColor("#212529")
    TEXT_SECONDARY = colors.HexColor("#6C757D")

    def __init__(self, filepath: Path, bill, company):
        self.filepath = filepath
        self.bill = bill
        self.company = company
        self.width, self.height = A4
        self.c = canvas.Canvas(str(filepath), pagesize=A4)
        self.margin = 40
        self.left = self.margin
        self.right = self.width - self.margin
        self.content_width = self.right - self.left
        self.y = self.height - self.margin

    def render(self) -> None:
        self._draw_header()
        self._draw_info_section()
        self._draw_items_table()
        self._draw_totals()
        self._draw_notes()
        self._draw_footer()
        self.c.save()

    def _draw_header(self) -> None:
        """Top banner with company name and VENDOR BILL title."""
        banner_h = 60
        self.c.setFillColor(self.HEADER_BG)
        self.c.rect(0, self.height - banner_h, self.width, banner_h, fill=True, stroke=False)

        self.c.setFillColor(self.HEADER_TEXT)
        self.c.setFont("Helvetica-Bold", 16)
        company_name = getattr(self.company, "name", "Company") or "Company"
        self.c.drawString(self.left, self.height - 30, company_name)

        self.c.setFont("Helvetica", 9)
        addr_parts = []
        for attr in ("address_line1", "city", "state", "zip_code"):
            val = getattr(self.company, attr, None)
            if val:
                addr_parts.append(str(val))
        if addr_parts:
            self.c.drawString(self.left, self.height - 44, ", ".join(addr_parts))

        self.c.setFont("Helvetica-Bold", 18)
        self.c.drawRightString(self.right, self.height - 32, "VENDOR BILL")

        self.y = self.height - banner_h - 20

    def _draw_info_section(self) -> None:
        """Two-column info section: bill details on left, vendor on right."""
        bill = self.bill
        vendor = getattr(bill, "vendor", None)

        # Left column ΓÇö Bill details
        self.c.setFont("Helvetica-Bold", 10)
        self.c.setFillColor(self.TEXT_PRIMARY)
        self.c.drawString(self.left, self.y, "Bill Details")
        self.y -= 16

        date_val = getattr(bill, "bill_date", getattr(bill, "return_date", None))
        details = [
            ("Bill No", getattr(bill, "bill_number", getattr(bill, "return_number", "-"))),
            ("Date", date_val.strftime("%d-%b-%Y") if date_val else "-"),
            ("Reference", getattr(bill, "reference_number", None) or "-"),
            ("Status", (getattr(bill, "status", "active") or "active").title()),
        ]
        if getattr(bill, "supplier_gstin", None):
            details.append(("Supplier GSTIN", bill.supplier_gstin))

        self.c.setFont("Helvetica", 9)
        for label, value in details:
            self.c.setFillColor(self.TEXT_SECONDARY)
            self.c.drawString(self.left, self.y, f"{label}:")
            self.c.setFillColor(self.TEXT_PRIMARY)
            self.c.drawString(self.left + 100, self.y, str(value or "-"))
            self.y -= 14

        # Right column ΓÇö Vendor details
        if vendor:
            vy = self.y + len(details) * 14
            mid = self.left + self.content_width * 0.55
            self.c.setFont("Helvetica-Bold", 10)
            self.c.setFillColor(self.TEXT_PRIMARY)
            self.c.drawString(mid, vy, "Vendor")
            vy -= 16
            v_details = [
                ("Name", getattr(vendor, "name", "-")),
                ("GSTIN", getattr(vendor, "gstin", None) or "-"),
                ("Phone", getattr(vendor, "phone", None) or getattr(vendor, "mobile", None) or "-"),
                ("Email", getattr(vendor, "email", None) or "-"),
            ]
            self.c.setFont("Helvetica", 9)
            for label, value in v_details:
                self.c.setFillColor(self.TEXT_SECONDARY)
                self.c.drawString(mid, vy, f"{label}:")
                self.c.setFillColor(self.TEXT_PRIMARY)
                self.c.drawString(mid + 60, vy, str(value or "-"))
                vy -= 14

        self.y -= 10
        # Divider line
        self.c.setStrokeColor(self.BORDER)
        self.c.setLineWidth(0.5)
        self.c.line(self.left, self.y, self.right, self.y)
        self.y -= 14

    def _draw_items_table(self) -> None:
        """Professional bordered items table."""
        headers = ["#", "Product", "UOM", "Qty", "Rate", "GST %", "Tax", "Amount"]
        col_widths = [25, 165, 50, 50, 70, 50, 65, 70]
        row_height = 18

        # Table header
        self.c.setFillColor(self.TABLE_HEADER_BG)
        self.c.rect(self.left, self.y - row_height, self.content_width, row_height, fill=True, stroke=False)
        self.c.setFillColor(colors.white)
        self.c.setFont("Helvetica-Bold", 8)
        x = self.left + 4
        for i, header in enumerate(headers):
            if i >= 3:
                self.c.drawRightString(x + col_widths[i] - 4, self.y - 13, header)
            else:
                self.c.drawString(x, self.y - 13, header)
            x += col_widths[i]
        self.y -= row_height

        # Table rows
        items = getattr(self.bill, "items", []) or []
        self.c.setFont("Helvetica", 8)
        for idx, item in enumerate(items, start=1):
            if getattr(item, "is_deleted", False):
                continue
            if idx % 2 == 0:
                self.c.setFillColor(self.TABLE_ALT_ROW)
                self.c.rect(self.left, self.y - row_height, self.content_width, row_height, fill=True, stroke=False)

            self.c.setFillColor(self.TEXT_PRIMARY)
            x = self.left + 4
            desc = getattr(item, "description", None) or ""
            prod_name = ""
            if hasattr(item, "product") and item.product:
                prod_name = getattr(item.product, "name", "")

            product_name = prod_name
            if desc and desc != prod_name:
                product_name = f"{prod_name} - {desc}" if prod_name else desc

            values = [
                str(idx),
                product_name[:35],
                str(getattr(item, "uom", "Nos") or "Nos"),
                f"{float(item.quantity or 0):g}",
                f"{float(item.purchase_cost or 0):,.2f}",
                f"{float(item.tax_rate or 0):g}%",
                f"{float(item.tax_amount or 0):,.2f}",
                f"{float(item.total_amount or 0):,.2f}",
            ]
            for i, value in enumerate(values):
                if i >= 3:
                    self.c.drawRightString(x + col_widths[i] - 4, self.y - 13, value)
                else:
                    self.c.drawString(x, self.y - 13, value)
                x += col_widths[i]
            self.y -= row_height

            if self.y < 120:
                self.c.showPage()
                self.y = self.height - self.margin

        # Bottom border
        self.c.setStrokeColor(self.BORDER)
        self.c.setLineWidth(0.5)
        self.c.line(self.left, self.y, self.right, self.y)
        self.y -= 10

    def _draw_totals(self) -> None:
        """Right-aligned totals block."""
        bill = self.bill
        symbol = self.company.currency_symbol if hasattr(self.company, 'currency_symbol') and self.company.currency_symbol else "Γé╣"
        totals = [
            ("Taxable Amount", f"{symbol} {float(bill.taxable_amount or 0):,.2f}"),
            ("Tax Amount", f"{symbol} {float(bill.tax_amount or 0):,.2f}"),
        ]

        credit = float(getattr(bill, 'credit_amount', 0) or 0)
        debit = float(getattr(bill, 'debit_amount', 0) or 0)

        if credit > 0:
            totals.append(("Credit Amount", f"-{symbol} {credit:,.2f}"))
        if debit > 0:
            totals.append(("Debit Amount", f"{symbol} {debit:,.2f}"))

        grand = ("Grand Total", f"{symbol} {float(bill.total_amount or 0):,.2f}")

        self.c.setFont("Helvetica", 9)
        x_label = self.right - 200
        x_value = self.right
        for label, value in totals:
            self.c.setFillColor(self.TEXT_SECONDARY)
            self.c.drawString(x_label, self.y, label)
            self.c.setFillColor(self.TEXT_PRIMARY)
            self.c.drawRightString(x_value, self.y, value)
            self.y -= 16

        # Grand total with accent bar
        self.c.setFillColor(self.ACCENT)
        self.c.rect(x_label - 5, self.y - 4, 205, 18, fill=True, stroke=False)
        self.c.setFillColor(colors.white)
        self.c.setFont("Helvetica-Bold", 10)
        self.c.drawString(x_label, self.y, grand[0])
        self.c.drawRightString(x_value, self.y, grand[1])
        self.y -= 30

    def _draw_notes(self) -> None:
        """Optional notes section."""
        notes = getattr(self.bill, "notes", None)
        if not notes:
            return
        self.c.setFont("Helvetica-Bold", 9)
        self.c.setFillColor(self.TEXT_PRIMARY)
        self.c.drawString(self.left, self.y, "Notes")
        self.y -= 14
        self.c.setFont("Helvetica", 8)
        self.c.setFillColor(self.TEXT_SECONDARY)
        for line in str(notes).split("\n")[:6]:
            self.c.drawString(self.left, self.y, line[:100])
            self.y -= 12

    def _draw_footer(self) -> None:
        """Simple footer with generation timestamp."""
        from datetime import datetime
        self.c.setFont("Helvetica", 7)
        self.c.setFillColor(self.TEXT_SECONDARY)
        self.c.drawString(self.left, 25, f"Generated on {datetime.now().strftime('%d-%b-%Y %H:%M')}")
        self.c.drawRightString(self.right, 25, "Powered by ZenithX ERP")


class _PaymentHistoryPDFRenderer:
    """Clean, professional Payment History PDF report matching top ERP standards."""

    HEADER_BG = colors.HexColor("#1A2B4A")
    HEADER_TEXT = colors.white
    TABLE_HEADER_BG = colors.HexColor("#34495E")
    TABLE_ALT_ROW = colors.HexColor("#F4F6F9")
    ACCENT = colors.HexColor("#2C7BE5")
    BORDER = colors.HexColor("#DEE2E6")
    TEXT_PRIMARY = colors.HexColor("#212529")
    TEXT_SECONDARY = colors.HexColor("#6C757D")

    def __init__(self, filepath: Path, company: Any, entity_title: str, entity_details: list[tuple[str, str]], payments: list[dict]):
        self.filepath = filepath
        self.company = company
        self.entity_title = entity_title
        self.entity_details = entity_details
        self.payments = payments
        self.width, self.height = A4
        self.c = canvas.Canvas(str(filepath), pagesize=A4)
        self.margin = 40
        self.left = self.margin
        self.right = self.width - self.margin
        self.content_width = self.right - self.left
        self.y = self.height - self.margin

    def render(self) -> None:
        self._draw_header()
        self._draw_info_section()
        self._draw_table_and_totals()
        self._draw_footer()
        self.c.save()

    def _draw_header(self) -> None:
        banner_h = 60
        self.c.setFillColor(self.HEADER_BG)
        self.c.rect(0, self.height - banner_h, self.width, banner_h, fill=True, stroke=False)
        self.c.setFillColor(self.HEADER_TEXT)
        self.c.setFont("Helvetica-Bold", 16)
        if isinstance(self.company, dict):
            company_name = str(self.company.get("name", "Company") or "Company")
            addr_parts = [str(self.company.get(k)) for k in ("address_line1", "city", "state", "zip_code") if self.company.get(k)]
        else:
            company_name = str(getattr(self.company, "name", "Company") or "Company")
            addr_parts = [str(getattr(self.company, attr)) for attr in ("address_line1", "city", "state", "zip_code") if getattr(self.company, attr, None)]
        self.c.drawString(self.left, self.height - 30, company_name)
        self.c.setFont("Helvetica", 9)
        if addr_parts:
            self.c.drawString(self.left, self.height - 44, ", ".join(addr_parts))
        self.c.setFont("Helvetica-Bold", 16)
        self.c.drawRightString(self.right, self.height - 32, "PAYMENT HISTORY")
        self.y = self.height - banner_h - 20

    def _draw_info_section(self) -> None:
        self.c.setFont("Helvetica-Bold", 11)
        self.c.setFillColor(self.TEXT_PRIMARY)
        self.c.drawString(self.left, self.y, self.entity_title or "Account Details")
        self.y -= 16
        self.c.setFont("Helvetica", 9)
        for label, val in (self.entity_details or []):
            self.c.setFillColor(self.TEXT_SECONDARY)
            self.c.drawString(self.left, self.y, f"{label}:")
            self.c.setFillColor(self.TEXT_PRIMARY)
            self.c.drawString(self.left + 100, self.y, str(val or "-"))
            self.y -= 14
        self.y -= 10

    def _draw_table_and_totals(self) -> None:
        symbol = self.company.currency_symbol if hasattr(self.company, 'currency_symbol') and self.company.currency_symbol else "Γé╣"
        headers = ["Date", "Method", "Reference", "Remarks", f"Amount ({symbol})"]
        widths = [75, 90, 100, 150, 100]
        row_h = 22
        self._draw_table_header(headers, widths, row_h)

        total_paid = 0.0
        self.c.setFont("Helvetica", 9)
        for idx, p in enumerate(self.payments or []):
            if self.y < 80:
                self._draw_footer()
                self.c.showPage()
                self.y = self.height - self.margin
                self._draw_table_header(headers, widths, row_h)
                self.c.setFont("Helvetica", 9)

            if isinstance(p, dict):
                date_str = str(p.get("payment_date", "") or "")
                method_val = p.get("payment_method", "")
                method_str = method_val.value if hasattr(method_val, "value") else str(method_val or "")
                ref_str = str(p.get("reference_number", "") or "-")
                rem_str = str(p.get("remarks", "") or p.get("notes", "") or "-")
                amt = float(p.get("amount") or 0)
            else:
                date_str = str(getattr(p, "payment_date", "") or "")
                method_val = getattr(p, "payment_method", "")
                method_str = method_val.value if hasattr(method_val, "value") else str(method_val or "")
                ref_str = str(getattr(p, "reference_number", "") or "-")
                rem_str = str(getattr(p, "remarks", "") or getattr(p, "notes", "") or "-")
                amt = float(getattr(p, "amount", 0) or 0)

            total_paid += amt
            if idx % 2 == 1:
                self.c.setFillColor(self.TABLE_ALT_ROW)
                self.c.rect(self.left, self.y - row_h, self.content_width, row_h, fill=True, stroke=False)
            self.c.setFillColor(self.BORDER)
            self.c.rect(self.left, self.y - row_h, self.content_width, row_h, fill=False, stroke=True)

            self.c.setFillColor(self.TEXT_PRIMARY)
            x_cursor = self.left
            for c_idx, val_str in enumerate([date_str[:12], method_str.replace("_", " ").title()[:15], ref_str[:16], rem_str[:25], f"{amt:,.2f}"]):
                if c_idx == 4:
                    self.c.drawRightString(x_cursor + widths[c_idx] - 6, self.y - 15, val_str)
                else:
                    self.c.drawString(x_cursor + 6, self.y - 15, val_str)
                x_cursor += widths[c_idx]
            self.y -= row_h

        self.y -= 15
        if self.y < 60:
            self._draw_footer()
            self.c.showPage()
            self.y = self.height - self.margin
        self.c.setFillColor(self.ACCENT)
        self.c.rect(self.right - 220, self.y - 4, 220, 20, fill=True, stroke=False)
        self.c.setFillColor(colors.white)
        self.c.setFont("Helvetica-Bold", 10)
        self.c.drawString(self.right - 210, self.y + 2, "Total Amount Paid:")
        symbol = self.company.currency_symbol if hasattr(self.company, 'currency_symbol') and self.company.currency_symbol else "Γé╣"
        self.c.drawRightString(self.right - 10, self.y + 2, f"{symbol} {total_paid:,.2f}")
        self.y -= 30

    def _draw_table_header(self, headers: list[str], widths: list[int], row_h: int) -> None:
        self.c.setFillColor(self.TABLE_HEADER_BG)
        self.c.rect(self.left, self.y - row_h, self.content_width, row_h, fill=True, stroke=False)
        self.c.setFillColor(colors.white)
        self.c.setFont("Helvetica-Bold", 9)
        x_cursor = self.left
        for c_idx, h in enumerate(headers):
            if c_idx == 4:
                self.c.drawRightString(x_cursor + widths[c_idx] - 6, self.y - 15, h)
            else:
                self.c.drawString(x_cursor + 6, self.y - 15, h)
            x_cursor += widths[c_idx]
        self.y -= row_h

    def _draw_footer(self) -> None:
        """Simple footer with generation timestamp."""
        from datetime import datetime
        self.c.setFont("Helvetica", 7)
        self.c.setFillColor(self.TEXT_SECONDARY)
        self.c.drawString(self.left, 25, f"Generated on {datetime.now().strftime('%d-%b-%Y %H:%M')}")
        self.c.drawRightString(self.right, 25, "Powered by ZenithX ERP")


class _ReportPDFRenderer:
    """Clean, professional Business Report PDF report matching top ERP standards."""

    HEADER_BG = colors.HexColor("#183A5D")
    HEADER_TEXT = colors.white
    TABLE_HEADER_BG = colors.HexColor("#2C5282")
    TABLE_ALT_ROW = colors.HexColor("#F7FAFC")
    BORDER = colors.HexColor("#E2E8F0")
    TEXT_PRIMARY = colors.HexColor("#1A202C")
    TEXT_SECONDARY = colors.HexColor("#718096")

    def __init__(self, filepath: Path, company: Any, report_title: str, headers: list[str], keys: list[str], widths: list[int], rows: list[dict]):
        self.filepath = filepath
        self.company = company
        self.report_title = report_title
        self.headers = headers
        self.keys = keys
        self.widths = widths
        self.rows = rows
        self.width, self.height = A4
        self.c = canvas.Canvas(str(filepath), pagesize=A4)
        self.margin = 35
        self.left = self.margin
        self.right = self.width - self.margin
        self.content_width = self.right - self.left
        self.y = self.height - self.margin

    def render(self) -> None:
        self._draw_header()
        self._draw_table()
        self._draw_footer()
        self.c.save()

    def _draw_header(self) -> None:
        banner_h = 60
        self.c.setFillColor(self.HEADER_BG)
        self.c.rect(0, self.height - banner_h, self.width, banner_h, fill=True, stroke=False)
        self.c.setFillColor(self.HEADER_TEXT)
        self.c.setFont("Helvetica-Bold", 16)
        if isinstance(self.company, dict):
            company_name = str(self.company.get("name", "Company") or "Company")
        else:
            company_name = str(getattr(self.company, "name", "Company") or "Company")
        self.c.drawString(self.left, self.height - 30, company_name)
        self.c.setFont("Helvetica", 10)
        self.c.drawRightString(self.right, self.height - 30, "BUSINESS REPORT")
        self.y = self.height - banner_h - 25

        self.c.setFillColor(self.TEXT_PRIMARY)
        self.c.setFont("Helvetica-Bold", 13)
        self.c.drawString(self.left, self.y, self.report_title)
        self.y -= 25

    def _draw_table(self) -> None:
        row_h = 22
        self._draw_table_header(row_h)
        self.c.setFont("Helvetica", 8)

        for idx, row in enumerate(self.rows):
            if self.y < 60:
                self._draw_footer()
                self.c.showPage()
                self.y = self.height - self.margin
                self._draw_table_header(row_h)
                self.c.setFont("Helvetica", 8)

            if idx % 2 == 1:
                self.c.setFillColor(self.TABLE_ALT_ROW)
                self.c.rect(self.left, self.y - row_h, self.content_width, row_h, fill=True, stroke=False)
            self.c.setFillColor(self.BORDER)
            self.c.rect(self.left, self.y - row_h, self.content_width, row_h, fill=False, stroke=True)

            self.c.setFillColor(self.TEXT_PRIMARY)
            x_cursor = self.left
            for c_idx, k in enumerate(self.keys):
                val = row.get(k, "")
                w = self.widths[c_idx]
                if isinstance(val, (int, float)):
                    val_str = f"{val:,.2f}"
                    self.c.drawRightString(x_cursor + w - 4, self.y - 15, val_str)
                else:
                    val_str = str(val or "")
                    if len(val_str) > int(w / 4):
                        val_str = val_str[:int(w / 4) - 2] + ".."
                    self.c.drawString(x_cursor + 4, self.y - 15, val_str)
                x_cursor += w
            self.y -= row_h

    def _draw_table_header(self, row_h: int) -> None:
        self.c.setFillColor(self.TABLE_HEADER_BG)
        self.c.rect(self.left, self.y - row_h, self.content_width, row_h, fill=True, stroke=False)
        self.c.setFillColor(colors.white)
        self.c.setFont("Helvetica-Bold", 8)
        x_cursor = self.left
        for c_idx, h in enumerate(self.headers):
            w = self.widths[c_idx]
            if c_idx >= len(self.keys) - 3 and any(x in h.lower() for x in ["amt", "tax", "total", "val"]):
                self.c.drawRightString(x_cursor + w - 4, self.y - 15, h)
            else:
                self.c.drawString(x_cursor + 4, self.y - 15, h)
            x_cursor += w
        self.y -= row_h

    def _draw_footer(self) -> None:
        from datetime import datetime
        self.c.setFont("Helvetica", 7)
        self.c.setFillColor(self.TEXT_SECONDARY)
        self.c.drawString(self.left, 25, f"Generated on {datetime.now().strftime('%d-%b-%Y %H:%M')}")
        self.c.drawRightString(self.right, 25, "Powered by ZenithX ERP")

class _VendorReturnPDFRenderer(_VendorBillPDFRenderer):
    """Simple, professional vendor return PDF ΓÇö extends vendor bill layout."""

    def _draw_header(self) -> None:
        """Top banner with company name and VENDOR RETURN title."""
        banner_h = 60
        self.c.setFillColor(self.HEADER_BG)
        self.c.rect(0, self.height - banner_h, self.width, banner_h, fill=True, stroke=False)

        self.c.setFillColor(self.HEADER_TEXT)
        self.c.setFont("Helvetica-Bold", 16)
        company_name = getattr(self.company, "name", "Company") or "Company"
        self.c.drawString(self.left, self.height - 30, company_name)

        self.c.setFont("Helvetica", 9)
        addr_parts = []
        for attr in ("address_line1", "city", "state", "zip_code"):
            val = getattr(self.company, attr, None)
            if val:
                addr_parts.append(str(val))
        if addr_parts:
            self.c.drawString(self.left, self.height - 44, ", ".join(addr_parts))

        self.c.setFont("Helvetica-Bold", 18)
        self.c.drawRightString(self.right, self.height - 32, "VENDOR RETURN")

        self.y = self.height - banner_h - 20

    def _draw_info_section(self) -> None:
        bill = self.bill
        vendor = getattr(bill, "vendor", None)

        self.c.setFont("Helvetica-Bold", 10)
        self.c.setFillColor(self.TEXT_PRIMARY)
        self.c.drawString(self.left, self.y, "Return Details")
        self.y -= 16

        date_val = getattr(bill, "return_date", None)
        details = [
            ("Return No", getattr(bill, "return_number", "-")),
            ("Date", date_val.strftime("%d-%b-%Y") if date_val else "-"),
            ("Status", (getattr(bill, "status", "active") or "active").title()),
        ]

        self.c.setFont("Helvetica", 9)
        for label, val in details:
            self.c.setFillColor(self.TEXT_SECONDARY)
            self.c.drawString(self.left, self.y, label)
            self.c.setFillColor(self.TEXT_PRIMARY)
            self.c.drawString(self.left + 60, self.y, f": {val}")
            self.y -= 14

        self.y += 14 * len(details) + 16

        x_right = self.width / 2 + 20
        self.c.setFont("Helvetica-Bold", 10)
        self.c.setFillColor(self.TEXT_PRIMARY)
        self.c.drawString(x_right, self.y, "Vendor Details")
        self.y -= 16

        if vendor:
            self.c.setFont("Helvetica", 9)
            self.c.drawString(x_right, self.y, getattr(vendor, "name", "Unknown"))
            self.y -= 14
            self.c.setFillColor(self.TEXT_SECONDARY)
            addr_parts = [getattr(vendor, "address_line1", None), getattr(vendor, "city", None), getattr(vendor, "state", None)]
            addr = ", ".join(str(p) for p in addr_parts if p)
            if addr:
                self.c.drawString(x_right, self.y, addr[:50])
                self.y -= 14
            gstin = getattr(vendor, "gstin", None)
            if gstin:
                self.c.drawString(x_right, self.y, f"GSTIN: {gstin}")
                self.y -= 14
        else:
            self.c.setFont("Helvetica", 9)
            self.c.setFillColor(self.TEXT_SECONDARY)
            self.c.drawString(x_right, self.y, "Vendor not specified")
            self.y -= 14

        self.y -= 20

    def _draw_items_table(self) -> None:
        headers = ["#", "Product", "UOM", "Qty", "Rate", "GST %", "Tax", "Amount"]
        col_widths = [25, 165, 50, 50, 70, 50, 65, 70]
        row_height = 18

        self.c.setFillColor(self.TABLE_HEADER_BG)
        self.c.rect(self.left, self.y - row_height, self.content_width, row_height, fill=True, stroke=False)
        self.c.setFillColor(colors.white)
        self.c.setFont("Helvetica-Bold", 8)
        x = self.left + 4
        for i, header in enumerate(headers):
            if i >= 3:
                self.c.drawRightString(x + col_widths[i] - 4, self.y - 13, header)
            else:
                self.c.drawString(x, self.y - 13, header)
            x += col_widths[i]
        self.y -= row_height

        items = getattr(self.bill, "items", []) or []
        self.c.setFont("Helvetica", 8)
        for idx, item in enumerate(items, start=1):
            if idx % 2 == 0:
                self.c.setFillColor(self.TABLE_ALT_ROW)
                self.c.rect(self.left, self.y - row_height, self.content_width, row_height, fill=True, stroke=False)

            self.c.setFillColor(self.TEXT_PRIMARY)
            x = self.left + 4
            prod_name = ""
            if hasattr(item, "product") and item.product:
                prod_name = getattr(item.product, "name", "")

            values = [
                str(idx),
                prod_name[:35],
                str(getattr(item, "unit", "Nos") or "Nos"),
                f"{float(item.quantity or 0):g}",
                f"{float(getattr(item, 'rate', 0) or 0):,.2f}",
                f"{float(item.tax_rate or 0):g}%",
                f"{float(item.tax_amount or 0):,.2f}",
                f"{float(item.total_amount or 0):,.2f}",
            ]
            for i, value in enumerate(values):
                if i >= 3:
                    self.c.drawRightString(x + col_widths[i] - 4, self.y - 13, value)
                else:
                    self.c.drawString(x, self.y - 13, value)
                x += col_widths[i]
            self.y -= row_height

            if self.y < 100:
                self.c.showPage()
                self.y = self.height - self.margin

        self.c.setStrokeColor(self.BORDER)
        self.c.setLineWidth(0.5)
        self.c.line(self.left, self.y, self.right, self.y)
        self.y -= 10

    def _draw_totals(self) -> None:
        bill = self.bill
        symbol = self.company.currency_symbol if hasattr(self.company, 'currency_symbol') and self.company.currency_symbol else "Γé╣"

        tax_amount = getattr(bill, "tax_amount", None)
        if tax_amount is None:
            tax_amount = sum(float(getattr(item, "tax_amount", 0) or 0) for item in getattr(bill, "items", []) or [])

        totals = [
            ("Tax Amount", f"{symbol} {float(tax_amount):,.2f}"),
        ]

        grand = ("Grand Total", f"{symbol} {float(getattr(bill, 'total_amount', 0) or 0):,.2f}")

        self.c.setFont("Helvetica", 9)
        x_label = self.right - 200
        x_value = self.right
        for label, value in totals:
            self.c.setFillColor(self.TEXT_SECONDARY)
            self.c.drawString(x_label, self.y, label)
            self.c.setFillColor(self.TEXT_PRIMARY)
            self.c.drawRightString(x_value, self.y, value)
            self.y -= 16

        self.c.setFillColor(self.ACCENT)
        self.c.rect(x_label - 5, self.y - 4, 205, 18, fill=True, stroke=False)
        self.c.setFillColor(colors.white)
        self.c.setFont("Helvetica-Bold", 10)
        self.c.drawString(x_label, self.y, grand[0])
        self.c.drawRightString(x_value, self.y, grand[1])
        self.y -= 30

class _SalesReturnPDFRenderer(_VendorReturnPDFRenderer):
    """Simple, professional sales return PDF ΓÇö extends vendor return layout."""

    def _draw_header(self) -> None:
        banner_h = 60
        self.c.setFillColor(self.HEADER_BG)
        self.c.rect(0, self.height - banner_h, self.width, banner_h, fill=True, stroke=False)

        self.c.setFillColor(self.HEADER_TEXT)
        self.c.setFont("Helvetica-Bold", 16)
        company_name = getattr(self.company, "name", "Company") or "Company"
        self.c.drawString(self.left, self.height - 30, company_name)

        self.c.setFont("Helvetica", 9)
        addr_parts = []
        for attr in ("address_line1", "city", "state", "zip_code"):
            val = getattr(self.company, attr, None)
            if val:
                addr_parts.append(str(val))
        if addr_parts:
            self.c.drawString(self.left, self.height - 44, ", ".join(addr_parts))

        self.c.setFont("Helvetica-Bold", 18)
        self.c.drawRightString(self.right, self.height - 32, "SALES RETURN")

        self.y = self.height - banner_h - 20

    def _draw_info_section(self) -> None:
        bill = self.bill
        customer = getattr(bill, "customer", None)

        self.c.setFont("Helvetica-Bold", 10)
        self.c.setFillColor(self.TEXT_PRIMARY)
        self.c.drawString(self.left, self.y, "Return Details")
        self.y -= 16

        date_val = getattr(bill, "return_date", None)
        details = [
            ("Return No", getattr(bill, "return_number", "-")),
            ("Date", date_val.strftime("%d-%b-%Y") if date_val else "-"),
            ("Status", (getattr(bill, "status", "active") or "active").title()),
        ]

        self.c.setFont("Helvetica", 9)
        for label, val in details:
            self.c.setFillColor(self.TEXT_SECONDARY)
            self.c.drawString(self.left, self.y, label)
            self.c.setFillColor(self.TEXT_PRIMARY)
            self.c.drawString(self.left + 60, self.y, f": {val}")
            self.y -= 14

        self.y += 14 * len(details) + 16

        x_right = self.width / 2 + 20
        self.c.setFont("Helvetica-Bold", 10)
        self.c.setFillColor(self.TEXT_PRIMARY)
        self.c.drawString(x_right, self.y, "Customer Details")
        self.y -= 16

        if customer:
            self.c.setFont("Helvetica", 9)
            self.c.drawString(x_right, self.y, getattr(customer, "name", "Unknown"))
            self.y -= 14
            self.c.setFillColor(self.TEXT_SECONDARY)
            addr_parts = [getattr(customer, "billing_address_line1", None), getattr(customer, "billing_city", None), getattr(customer, "billing_state", None)]
            addr = ", ".join(str(p) for p in addr_parts if p)
            if addr:
                self.c.drawString(x_right, self.y, addr[:50])
                self.y -= 14
            gstin = getattr(customer, "gstin", None)
            if gstin:
                self.c.drawString(x_right, self.y, f"GSTIN: {gstin}")
                self.y -= 14
        else:
            self.c.setFont("Helvetica", 9)
            self.c.setFillColor(self.TEXT_SECONDARY)
            self.c.drawString(x_right, self.y, "Customer not specified")
            self.y -= 14

        self.y -= 20

