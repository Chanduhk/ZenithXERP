"""
ZenithX ERP — String Utilities
"""

from __future__ import annotations

import re
import unicodedata
from typing import Optional


def slugify(value: str, max_length: int = 100) -> str:
    """Convert a string to a URL/file-safe slug.

    Args:
        value: The string to slugify.
        max_length: Maximum length of the output.

    Returns:
        Lowercase, hyphen-separated, ASCII-safe string.
    """
    value = unicodedata.normalize("NFKD", value)
    value = value.encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^\w\s-]", "", value).strip().lower()
    value = re.sub(r"[-\s]+", "-", value)
    return value[:max_length]


def truncate(value: str, max_length: int = 50, suffix: str = "...") -> str:
    """Truncate a string and append a suffix if it exceeds *max_length*."""
    if len(value) <= max_length:
        return value
    return value[: max_length - len(suffix)] + suffix


def mask_email(email: str) -> str:
    """Mask an email address for display (e.g. ``j***n@example.com``)."""
    if "@" not in email:
        return email
    local, domain = email.rsplit("@", 1)
    if len(local) <= 2:
        masked_local = local[0] + "***"
    else:
        masked_local = local[0] + "***" + local[-1]
    return f"{masked_local}@{domain}"


def mask_phone(phone: str) -> str:
    """Mask a phone number for display (e.g. ``+91****5678``)."""
    if len(phone) <= 4:
        return phone
    return phone[:3] + "****" + phone[-4:]


def format_currency(
    amount: float,
    symbol: str = "₹",
    decimals: int = 2,
) -> str:
    """Format a number as currency with Indian grouping.

    Indian grouping: 1,23,45,678.00

    Args:
        amount: The numeric value.
        symbol: Currency symbol.
        decimals: Decimal places.
    """
    is_negative = amount < 0
    amount = abs(amount)

    # Format with standard 2-decimal precision
    integer_part = int(amount)
    decimal_part = f"{amount - integer_part:.{decimals}f}"[1:]  # ".00"

    # Indian grouping: first 3 from right, then groups of 2
    int_str = str(integer_part)
    if len(int_str) > 3:
        last_three = int_str[-3:]
        rest = int_str[:-3]
        # Group the rest in pairs from right
        groups: list[str] = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        grouped = ",".join(groups) + "," + last_three
    else:
        grouped = int_str

    formatted = f"{symbol}{grouped}{decimal_part}"
    if is_negative:
        formatted = f"-{formatted}"
    return formatted


def to_title_case(value: Optional[str]) -> str:
    """Convert a string to title case, handling None."""
    if not value:
        return ""
    return value.strip().title()


def normalize_whitespace(value: str) -> str:
    """Collapse multiple whitespace characters into single spaces."""
    return re.sub(r"\s+", " ", value).strip()


def extract_initials(name: str, max_chars: int = 2) -> str:
    """Extract initials from a name (e.g. ``"John Doe"`` → ``"JD"``)."""
    parts = name.strip().split()
    initials = "".join(p[0].upper() for p in parts if p)
    return initials[:max_chars]
