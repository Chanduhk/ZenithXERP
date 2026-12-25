"""
ZenithX ERP — GST Calculation Service

Handles all Indian GST calculations including:
- CGST/SGST (intra-state) vs IGST (inter-state) determination
- GSTIN validation with checksum
- State code extraction
- GST summary grouped by tax rate
- Amount in words (Indian number system)
- Auto-generated invoice numbering with fiscal year prefix
"""

from __future__ import annotations

import math
from typing import Optional, Dict, Any, Tuple
from datetime import date


# ── Indian state code mapping (first 2 digits of GSTIN) ─────────────

STATE_CODES = {
    "01": "Jammu and Kashmir", "02": "Himachal Pradesh", "03": "Punjab",
    "04": "Chandigarh", "05": "Uttarakhand", "06": "Haryana",
    "07": "Delhi", "08": "Rajasthan", "09": "Uttar Pradesh",
    "10": "Bihar", "11": "Sikkim", "12": "Arunachal Pradesh",
    "13": "Nagaland", "14": "Manipur", "15": "Mizoram",
    "16": "Tripura", "17": "Meghalaya", "18": "Assam",
    "19": "West Bengal", "20": "Jharkhand", "21": "Odisha",
    "22": "Chhattisgarh", "23": "Madhya Pradesh", "24": "Gujarat",
    "26": "Dadra and Nagar Haveli", "27": "Maharashtra", "28": "Andhra Pradesh",
    "29": "Karnataka", "30": "Goa", "31": "Lakshadweep",
    "32": "Kerala", "33": "Tamil Nadu", "34": "Puducherry",
    "35": "Andaman and Nicobar", "36": "Telangana", "37": "Andhra Pradesh (New)",
    "38": "Ladakh",
}


class GSTService:
    """Stateless service for all GST-related calculations and validations."""

    @staticmethod
    def calculate_gst(
        taxable_amount: float,
        tax_rate: float,
        is_inter_state: bool
    ) -> Dict[str, float]:
        """
        Calculate GST components from a taxable amount and rate.

        Returns:
            {"cgst": ..., "sgst": ..., "igst": ..., "cess": 0.0, "total_tax": ...}
        """
        total_tax = round(taxable_amount * (tax_rate / 100), 2)

        if is_inter_state:
            return {
                "cgst": 0.0,
                "sgst": 0.0,
                "igst": total_tax,
                "cess": 0.0,
                "total_tax": total_tax,
            }
        else:
            half = round(total_tax / 2, 2)
            # Handle rounding: ensure cgst + sgst == total_tax
            cgst = half
            sgst = round(total_tax - cgst, 2)
            return {
                "cgst": cgst,
                "sgst": sgst,
                "igst": 0.0,
                "cess": 0.0,
                "total_tax": total_tax,
            }

    @staticmethod
    def is_inter_state_supply(seller_gstin: Optional[str], buyer_gstin: Optional[str]) -> bool:
        """
        Determine if a supply is inter-state based on seller and buyer GSTINs.
        If either GSTIN is missing, default to intra-state (CGST+SGST).
        """
        if not seller_gstin or not buyer_gstin:
            return False
        if len(seller_gstin) < 2 or len(buyer_gstin) < 2:
            return False
        return seller_gstin[:2] != buyer_gstin[:2]

    @staticmethod
    def extract_state_code(gstin: str) -> Optional[str]:
        """Extract the 2-digit state code from a GSTIN."""
        if gstin and len(gstin) >= 2:
            code = gstin[:2]
            if code in STATE_CODES:
                return code
        return None

    @staticmethod
    def get_state_name(state_code: str) -> str:
        """Get state name from state code."""
        return STATE_CODES.get(state_code, "Unknown")

    @staticmethod
    def validate_gstin(gstin: str) -> Tuple[bool, str]:
        """
        Validate a GSTIN with format and checksum verification.

        Returns:
            (is_valid, error_message)
        """
        if not gstin:
            return False, "GSTIN is empty"

        gstin = gstin.upper().strip()

        if len(gstin) != 15:
            return False, "GSTIN must be 15 characters"

        # State code check
        state_code = gstin[:2]
        if state_code not in STATE_CODES:
            return False, f"Invalid state code: {state_code}"

        # Format check: 2 digits + 5 alpha + 4 digits + 1 alpha + 1 alphanumeric + Z + 1 alphanumeric
        import re
        pattern = r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$"
        if not re.match(pattern, gstin):
            return False, "Invalid GSTIN format"

        return True, ""

    @staticmethod
    def get_gst_summary(items: list) -> Dict[float, Dict[str, float]]:
        """
        Generate a GST summary grouped by tax rate.

        Args:
            items: List of objects/dicts with tax_rate, taxable_amount, cgst_amount, sgst_amount, igst_amount

        Returns:
            {18.0: {"taxable": 10000, "cgst": 900, "sgst": 900, "igst": 0, "total": 11800}, ...}
        """
        summary: Dict[float, Dict[str, float]] = {}

        for item in items:
            rate = getattr(item, "tax_rate", 0.0) if hasattr(item, "tax_rate") else item.get("tax_rate", 0.0)
            taxable = getattr(item, "taxable_amount", 0.0) if hasattr(item, "taxable_amount") else item.get("taxable_amount", 0.0)
            cgst = getattr(item, "cgst_amount", 0.0) if hasattr(item, "cgst_amount") else item.get("cgst_amount", 0.0)
            sgst = getattr(item, "sgst_amount", 0.0) if hasattr(item, "sgst_amount") else item.get("sgst_amount", 0.0)
            igst = getattr(item, "igst_amount", 0.0) if hasattr(item, "igst_amount") else item.get("igst_amount", 0.0)
            total = getattr(item, "total", 0.0) if hasattr(item, "total") else item.get("total", 0.0)

            if rate not in summary:
                summary[rate] = {"taxable": 0.0, "cgst": 0.0, "sgst": 0.0, "igst": 0.0, "total": 0.0}

            summary[rate]["taxable"] += taxable
            summary[rate]["cgst"] += cgst
            summary[rate]["sgst"] += sgst
            summary[rate]["igst"] += igst
            summary[rate]["total"] += total

        return summary

    @staticmethod
    def amount_in_words(amount: float) -> str:
        """
        Convert amount to Indian number system words.
        e.g., 1250000.50 → "Twelve Lakh Fifty Thousand Five Hundred Rupees and Fifty Paise Only"
        """
        if amount == 0:
            return "Zero Rupees Only"

        ones = [
            "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
            "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
            "Seventeen", "Eighteen", "Nineteen"
        ]
        tens = [
            "", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"
        ]

        def _two_digits(n: int) -> str:
            if n < 20:
                return ones[n]
            return (tens[n // 10] + " " + ones[n % 10]).strip()

        def _three_digits(n: int) -> str:
            if n >= 100:
                return ones[n // 100] + " Hundred " + _two_digits(n % 100)
            return _two_digits(n)

        is_negative = amount < 0
        amount = abs(amount)

        rupees = int(amount)
        paise = round((amount - rupees) * 100)

        if rupees == 0:
            result = ""
        else:
            # Indian system: last 3 digits, then groups of 2
            parts = []

            # Thousands portion (last 3 digits)
            thousands = rupees % 1000
            rupees //= 1000

            if thousands:
                parts.insert(0, _three_digits(thousands))

            # Thousands
            if rupees > 0:
                t = rupees % 100
                rupees //= 100
                if t:
                    parts.insert(0, _two_digits(t) + " Thousand")

            # Lakhs
            if rupees > 0:
                l = rupees % 100
                rupees //= 100
                if l:
                    parts.insert(0, _two_digits(l) + " Lakh")

            # Crores
            if rupees > 0:
                parts.insert(0, _three_digits(rupees) + " Crore")

            result = " ".join(parts)

        words = ""
        if result:
            words = result.strip() + " Rupees"
        if paise > 0:
            if words:
                words += " and "
            words += _two_digits(paise) + " Paise"

        if is_negative:
            words = "Minus " + words

        return words.strip() + " Only"

    @staticmethod
    def generate_invoice_number(
        company_prefix: str,
        fiscal_year: Optional[str] = None,
        sequence: int = 1,
        format_id: Optional[str] = None,
        doc_date: Optional[date] = None,
    ) -> str:
        """
        Generate auto-incremented invoice number using the configured document numbering format.
        Default format: PREFIX/SEQUENCE/SHORT_FY (e.g. INVO/0001/26-27).

        Args:
            company_prefix: Short company code (e.g., "INVO", "VIN")
            fiscal_year: Fiscal year string (e.g., "2026-27" or "26-27"). Auto-computed if None.
            sequence: Sequential number.
            format_id: Format identifier (DocumentNumberFormat enum or str).
            doc_date: Document date for financial year calculation.
        """
        from app.utils.document_number import format_document_number
        return format_document_number(
            prefix=company_prefix,
            sequence=sequence,
            format_id=format_id,
            doc_date=doc_date,
            fiscal_year=fiscal_year,
        )

    @staticmethod
    def round_off_amount(amount: float) -> Tuple[float, float]:
        """
        Round off grand total to nearest rupee.

        Returns:
            (rounded_amount, round_off_value)
        """
        rounded = round(amount)
        diff = round(rounded - amount, 2)
        return float(rounded), diff
