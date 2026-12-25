"""
ZenithX ERP — Canonical Document Numbering Utility

Provides centralized formatting, parsing, and sequence calculation for
Invoices, Quotations, and other numbered documents across the five supported formats.

Supported Formats:
    1. PREFIX_SEQ_FY_SHORT:           {PREFIX}/{SEQ:04}/{FY_SHORT}       (e.g., INVO/0002/26-27)
    2. PREFIX_FY_SHORT_SEQ:           {PREFIX}/{FY_SHORT}/{SEQ:04}       (e.g., INVO/26-27/0002)
    3. PREFIX_SEQ_FY_SHORT_HYPHEN:    {PREFIX}-{SEQ:04}-{FY_SHORT}       (e.g., INVO-0002-26-27)
    4. PREFIX_SEQ_FY_SHORT_UNDERSCORE: {PREFIX}_{SEQ:04}_{FY_SHORT}      (e.g., INVO_0002_26-27)
    5. PREFIX_FY_FULL_SEQ:            {PREFIX}/{FY_FULL}/{SEQ:04}        (e.g., INVO/2026-27/0002)
"""

from __future__ import annotations

import re
from datetime import date, datetime
from enum import Enum
from typing import Iterable, Optional, Tuple

from app.core.constants import AppConstants
from app.utils.date_utils import get_financial_year, utc_now


class DocumentNumberFormat(str, Enum):
    PREFIX_SEQ_FY_SHORT = "PREFIX_SEQ_FY_SHORT"
    PREFIX_FY_SHORT_SEQ = "PREFIX_FY_SHORT_SEQ"
    PREFIX_SEQ_FY_SHORT_HYPHEN = "PREFIX_SEQ_FY_SHORT_HYPHEN"
    PREFIX_SEQ_FY_SHORT_UNDERSCORE = "PREFIX_SEQ_FY_SHORT_UNDERSCORE"
    PREFIX_FY_FULL_SEQ = "PREFIX_FY_FULL_SEQ"

    @classmethod
    def default(cls) -> DocumentNumberFormat:
        return cls.PREFIX_SEQ_FY_SHORT

    @classmethod
    def is_valid(cls, format_id: str) -> bool:
        return format_id in cls._value2member_map_


DEFAULT_FORMAT = DocumentNumberFormat.PREFIX_SEQ_FY_SHORT.value


def get_short_financial_year(fy_full: str) -> str:
    """Convert full financial year '2026-27' to short financial year '26-27'."""
    parts = fy_full.split("-")
    if len(parts) == 2:
        return f"{parts[0][-2:]}-{parts[1][-2:]}"
    return fy_full


def _coerce_date(dt: Optional[date | datetime | str] = None) -> date:
    """Coerce a date, datetime, ISO string, or None to a date object."""
    if dt is None:
        return date.today()
    if isinstance(dt, datetime):
        return dt.date()
    if isinstance(dt, str):
        return date.fromisoformat(dt.strip()[:10])
    return dt


def resolve_financial_years(dt: Optional[date | datetime | str] = None) -> Tuple[str, str]:
    """Return a tuple of (full_fy, short_fy), e.g. ('2026-27', '26-27').

    Respects the application's FINANCIAL_YEAR_START_MONTH (default 4 = April).
    """
    resolved_date = _coerce_date(dt)

    start_month = AppConstants.FINANCIAL_YEAR_START_MONTH
    if resolved_date.month >= start_month:
        fy_start = resolved_date.year
    else:
        fy_start = resolved_date.year - 1

    fy_full = f"{fy_start}-{str(fy_start + 1)[-2:]}"
    fy_short = f"{str(fy_start)[-2:]}-{str(fy_start + 1)[-2:]}"
    return fy_full, fy_short


def format_document_number(
    prefix: str,
    sequence: int,
    format_id: Optional[str] = None,
    doc_date: Optional[date | datetime | str] = None,
    fiscal_year: Optional[str] = None,
) -> str:
    """Generate a canonical document number.

    Args:
        prefix: Company document prefix (e.g. 'INVO', 'INV', 'QTN').
        sequence: Sequential integer (> 0).
        format_id: One of the five DocumentNumberFormat identifiers.
        doc_date: Document date for dynamic financial year resolution.
        fiscal_year: Optional explicit fiscal year string (full or short).

    Returns:
        Formatted document number string (e.g. 'INVO/0002/26-27').
    """
    clean_prefix = (prefix or "DOC").strip()
    clean_format = format_id if format_id and DocumentNumberFormat.is_valid(format_id) else DEFAULT_FORMAT

    # Resolve financial years
    if fiscal_year:
        if len(fiscal_year) == 5 and "-" in fiscal_year:  # e.g. "26-27"
            fy_short = fiscal_year
            fy_full = f"20{fiscal_year}"
        else:  # e.g. "2026-27"
            fy_full = fiscal_year
            fy_short = get_short_financial_year(fiscal_year)
    else:
        fy_full, fy_short = resolve_financial_years(doc_date)

    # 4-digit zero-padding minimum; numbers > 9999 preserve all digits without truncation
    seq_str = f"{sequence:04d}" if sequence < 10000 else str(sequence)

    if clean_format == DocumentNumberFormat.PREFIX_SEQ_FY_SHORT.value:
        return f"{clean_prefix}/{seq_str}/{fy_short}"
    elif clean_format == DocumentNumberFormat.PREFIX_FY_SHORT_SEQ.value:
        return f"{clean_prefix}/{fy_short}/{seq_str}"
    elif clean_format == DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_HYPHEN.value:
        return f"{clean_prefix}-{seq_str}-{fy_short}"
    elif clean_format == DocumentNumberFormat.PREFIX_SEQ_FY_SHORT_UNDERSCORE.value:
        return f"{clean_prefix}_{seq_str}_{fy_short}"
    elif clean_format == DocumentNumberFormat.PREFIX_FY_FULL_SEQ.value:
        return f"{clean_prefix}/{fy_full}/{seq_str}"
    else:
        # Fallback to default format 1
        return f"{clean_prefix}/{seq_str}/{fy_short}"


def parse_document_number(document_number: str, prefix: str) -> Optional[Tuple[str, int]]:
    """Parse a document number into its (financial_year, sequence).

    Recognizes all five supported formats as well as legacy formats
    (3-digit sequence, calendar year, etc.).

    Returns:
        (fy_string, sequence) or None if unparseable.
    """
    if not document_number or not prefix:
        return None

    doc_num = document_number.strip()
    clean_prefix = prefix.strip()
    esc = re.escape(clean_prefix)

    # 1. Delimiter '/'
    # Format 1 & Full FY variant: PREFIX/SEQ/FY (e.g. INVO/0002/26-27 or INVO/0002/2026-27)
    m = re.match(rf"^{esc}/(\d+)/(\d{{2}}-\d{{2}}|\d{{4}}-\d{{2}})$", doc_num, re.IGNORECASE)
    if m:
        return m.group(2), int(m.group(1))

    # Format 2 & Format 5: PREFIX/FY/SEQ (e.g. INVO/26-27/0002 or INVO/2026-27/0002 or legacy 3-digit INV/2026-27/001)
    m = re.match(rf"^{esc}/(\d{{2}}-\d{{2}}|\d{{4}}-\d{{2}})/(\d+)$", doc_num, re.IGNORECASE)
    if m:
        return m.group(1), int(m.group(2))

    # Legacy Quotation: PREFIX/CALENDAR_YEAR/SEQ (e.g. QTN/2026/0001)
    m = re.match(rf"^{esc}/(\d{{4}})/(\d+)$", doc_num, re.IGNORECASE)
    if m:
        return m.group(1), int(m.group(2))

    # 2. Delimiter '-'
    # Format 3: PREFIX-SEQ-FY (e.g. INVO-0002-26-27 or INVO-0002-2026-27)
    m = re.match(rf"^{esc}-(\d+)-(\d{{2}}-\d{{2}}|\d{{4}}-\d{{2}})$", doc_num, re.IGNORECASE)
    if m:
        return m.group(2), int(m.group(1))

    # Hyphen variant: PREFIX-FY-SEQ (e.g. INVO-26-27-0002)
    m = re.match(rf"^{esc}-(\d{{2}}-\d{{2}}|\d{{4}}-\d{{2}})-(\d+)$", doc_num, re.IGNORECASE)
    if m:
        return m.group(1), int(m.group(2))

    # 3. Delimiter '_'
    # Format 4: PREFIX_SEQ_FY (e.g. INVO_0002_26-27 or INVO_0002_2026-27)
    m = re.match(rf"^{esc}_(\d+)_(\d{{2}}-\d{{2}}|\d{{4}}-\d{{2}})$", doc_num, re.IGNORECASE)
    if m:
        return m.group(2), int(m.group(1))

    # Underscore variant: PREFIX_FY_SEQ (e.g. INVO_26-27_0002)
    m = re.match(rf"^{esc}_(\d{{2}}-\d{{2}}|\d{{4}}-\d{{2}})_(\d+)$", doc_num, re.IGNORECASE)
    if m:
        return m.group(1), int(m.group(2))

    return None


def extract_document_parts(
    document_number: str,
    fallback_prefix: Optional[str] = None,
) -> Optional[Tuple[str, Optional[str], int]]:
    """Extract (prefix, financial_year, sequence) from a document number.

    Supports all five standard formats as well as legacy 3-digit, calendar-year,
    and simple hyphenated document numbers.

    Returns:
        (prefix, financial_year, sequence) or None if unparseable.
    """
    if not document_number:
        return None

    doc_num = document_number.strip()

    # 1. If fallback_prefix provided, try matching with the known prefix first
    if fallback_prefix:
        p_clean = fallback_prefix.strip()
        esc = re.escape(p_clean)

        # PREFIX/SEQ/FY
        m = re.match(rf"^{esc}/(\d+)/(\d{{2}}-\d{{2}}|\d{{4}}-\d{{2}})$", doc_num, re.IGNORECASE)
        if m:
            return p_clean, m.group(2), int(m.group(1))

        # PREFIX/FY/SEQ
        m = re.match(rf"^{esc}/(\d{{2}}-\d{{2}}|\d{{4}}-\d{{2}})/(\d+)$", doc_num, re.IGNORECASE)
        if m:
            return p_clean, m.group(1), int(m.group(2))

        # PREFIX/CALENDAR_YEAR/SEQ (legacy quotation)
        m = re.match(rf"^{esc}/(\d{{4}})/(\d+)$", doc_num, re.IGNORECASE)
        if m:
            return p_clean, m.group(1), int(m.group(2))

        # PREFIX-SEQ-FY
        m = re.match(rf"^{esc}-(\d+)-(\d{{2}}-\d{{2}}|\d{{4}}-\d{{2}})$", doc_num, re.IGNORECASE)
        if m:
            return p_clean, m.group(2), int(m.group(1))

        # PREFIX-FY-SEQ
        m = re.match(rf"^{esc}-(\d{{2}}-\d{{2}}|\d{{4}}-\d{{2}})-(\d+)$", doc_num, re.IGNORECASE)
        if m:
            return p_clean, m.group(1), int(m.group(2))

        # PREFIX_SEQ_FY
        m = re.match(rf"^{esc}_(\d+)_(\d{{2}}-\d{{2}}|\d{{4}}-\d{{2}})$", doc_num, re.IGNORECASE)
        if m:
            return p_clean, m.group(2), int(m.group(1))

        # PREFIX_FY_SEQ
        m = re.match(rf"^{esc}_(\d{{2}}-\d{{2}}|\d{{4}}-\d{{2}})_(\d+)$", doc_num, re.IGNORECASE)
        if m:
            return p_clean, m.group(1), int(m.group(2))

        # PREFIX-SEQ (simple legacy)
        m = re.match(rf"^{esc}-(\d+)$", doc_num, re.IGNORECASE)
        if m:
            return p_clean, None, int(m.group(1))

    # 2. General parsing: infer prefix and delimiters
    # Delimiter '/'
    # Format 1 & Full FY: PREFIX/SEQ/FY
    m = re.match(r"^([A-Za-z0-9_-]+)/(\d+)/(\d{2}-\d{2}|\d{4}-\d{2})$", doc_num)
    if m:
        return m.group(1), m.group(3), int(m.group(2))

    # Format 2 & 5: PREFIX/FY/SEQ
    m = re.match(r"^([A-Za-z0-9_-]+)/(\d{2}-\d{2}|\d{4}-\d{2})/(\d+)$", doc_num)
    if m:
        return m.group(1), m.group(2), int(m.group(3))

    # Legacy Quotation: PREFIX/CALENDAR_YEAR/SEQ
    m = re.match(r"^([A-Za-z0-9_-]+)/(\d{4})/(\d+)$", doc_num)
    if m:
        return m.group(1), m.group(2), int(m.group(3))

    # Delimiter '-'
    # Format 3: PREFIX-SEQ-FY
    m = re.match(r"^([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*?)-(\d+)-(\d{2}-\d{2}|\d{4}-\d{2})$", doc_num)
    if m:
        return m.group(1), m.group(3), int(m.group(2))

    # Hyphen variant: PREFIX-FY-SEQ
    m = re.match(r"^([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*?)-(\d{2}-\d{2}|\d{4}-\d{2})-(\d+)$", doc_num)
    if m:
        return m.group(1), m.group(2), int(m.group(3))

    # Delimiter '_'
    # Format 4: PREFIX_SEQ_FY
    m = re.match(r"^([A-Za-z0-9]+(?:_[A-Za-z0-9]+)*?)_(\d+)_(\d{2}-\d{2}|\d{4}-\d{2})$", doc_num)
    if m:
        return m.group(1), m.group(3), int(m.group(2))

    # Underscore variant: PREFIX_FY_SEQ
    m = re.match(r"^([A-Za-z0-9]+(?:_[A-Za-z0-9]+)*?)_(\d{2}-\d{2}|\d{4}-\d{2})_(\d+)$", doc_num)
    if m:
        return m.group(1), m.group(2), int(m.group(3))

    # Simple legacy: PREFIX-SEQ or PREFIX_SEQ
    m = re.match(r"^([A-Za-z0-9]+)[-_](\d+)$", doc_num)
    if m:
        return m.group(1), None, int(m.group(2))

    return None


def convert_document_number(
    current_number: str,
    target_format: str,
    doc_date: Optional[date | datetime | str] = None,
    target_prefix: Optional[str] = None,
) -> Optional[str]:
    """Convert an existing document number into the target format while preserving its sequence.

    Args:
        current_number: Current document number (e.g. 'INVO/0001/26-27' or 'INV/2026-27/001').
        target_format: One of the five DocumentNumberFormat identifiers.
        doc_date: Date of document for financial year derivation if missing or ambiguous.
        target_prefix: Desired prefix (e.g. 'INVO'). If None, original prefix is preserved.

    Returns:
        New canonical document number string, or None if current_number is unparseable.
    """
    parts = extract_document_parts(current_number, fallback_prefix=target_prefix)
    if not parts:
        return None

    orig_prefix, orig_fy, seq = parts
    use_prefix = target_prefix if target_prefix else orig_prefix

    # Determine fiscal year to use
    if orig_fy and ("-" in orig_fy):
        fiscal_year = orig_fy
    else:
        # Derives FY from doc_date
        fiscal_year = None

    return format_document_number(
        prefix=use_prefix,
        sequence=seq,
        format_id=target_format,
        doc_date=doc_date,
        fiscal_year=fiscal_year,
    )


def calculate_next_sequence(
    existing_numbers: Iterable[str],
    prefix: str,
    target_fy_full: Optional[str] = None,
    target_fy_short: Optional[str] = None,
    calendar_year: Optional[str] = None,
    doc_date: Optional[date | datetime | str] = None,
) -> int:
    """Calculate the next sequence integer from existing document numbers.

    Extracts sequence numbers across all 5 formats and legacy formats within
    the target financial year.

    Args:
        existing_numbers: List/iterable of document number strings for the company.
        prefix: Company document prefix.
        target_fy_full: Full FY string (e.g. '2026-27'). If None, resolved from doc_date/today.
        target_fy_short: Short FY string (e.g. '26-27'). If None, resolved from doc_date/today.
        calendar_year: 4-digit calendar year (e.g. '2026').
        doc_date: Optional document date for FY/year resolution.

    Returns:
        The next sequence number (max existing sequence + 1, starting at 1).
    """
    resolved_date = _coerce_date(doc_date)
    if not target_fy_full or not target_fy_short:
        resolved_full, resolved_short = resolve_financial_years(resolved_date)
        target_fy_full = target_fy_full or resolved_full
        target_fy_short = target_fy_short or resolved_short

    if not calendar_year:
        calendar_year = str(resolved_date.year)

    accepted_fy_identifiers = {
        target_fy_full.lower(),
        target_fy_short.lower(),
        calendar_year.lower(),
    }

    max_seq = 0
    for num in existing_numbers:
        if not num:
            continue
        parsed = parse_document_number(num, prefix)
        if not parsed:
            # Fallback to general extractor
            parts = extract_document_parts(num, fallback_prefix=prefix)
            if parts and (parts[0].lower() == prefix.lower() or not prefix):
                _, fy_part, seq_part = parts
                if fy_part:
                    parsed = (fy_part, seq_part)
                else:
                    parsed = (target_fy_short, seq_part)

        if parsed:
            fy, seq = parsed
            if fy.lower() in accepted_fy_identifiers:
                if seq > max_seq:
                    max_seq = seq
        else:
            # Fallback for arbitrary or custom legacy numbers like PREFIX/2026-27/001
            # where prefix might have been passed as "INV/2026-27"
            parts = num.split("/")
            if len(parts) >= 3:
                try:
                    # If last part is an integer, check if it's the sequence
                    seq = int(parts[-1])
                    if seq > max_seq:
                        max_seq = seq
                except ValueError:
                    try:
                        seq = int(parts[1])
                        if seq > max_seq:
                            max_seq = seq
                    except ValueError:
                        pass

    return max_seq + 1

