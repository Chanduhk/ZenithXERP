"""
ZenithX ERP — Calculator Service

Pure-logic service for all Smart Calculator computations.
Uses Python Decimal for financial precision.
Implements a safe recursive-descent expression parser (no eval()).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from enum import Enum
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════════
# Safe Expression Parser (Recursive Descent)
# ═══════════════════════════════════════════════════════════════════════

class _TokenType(Enum):
    NUMBER = "NUMBER"
    PLUS = "+"
    MINUS = "-"
    MULTIPLY = "*"
    DIVIDE = "/"
    PERCENT = "%"
    LPAREN = "("
    RPAREN = ")"
    EOF = "EOF"


@dataclass
class _Token:
    type: _TokenType
    value: str


class ExpressionError(Exception):
    """Raised when the expression cannot be safely evaluated."""
    pass


class _Lexer:
    """Tokenizes a mathematical expression string."""

    _ALLOWED_CHARS = set("0123456789.+-*/×÷%() \t")

    def __init__(self, text: str):
        # Normalize visual operators to ASCII
        self._text = text.replace("×", "*").replace("÷", "/")
        self._pos = 0

    def tokenize(self) -> List[_Token]:
        tokens: List[_Token] = []
        while self._pos < len(self._text):
            ch = self._text[self._pos]

            if ch in " \t":
                self._pos += 1
                continue

            if ch in "0123456789.":
                tokens.append(self._read_number())
                continue

            token_map = {
                "+": _TokenType.PLUS,
                "-": _TokenType.MINUS,
                "*": _TokenType.MULTIPLY,
                "/": _TokenType.DIVIDE,
                "%": _TokenType.PERCENT,
                "(": _TokenType.LPAREN,
                ")": _TokenType.RPAREN,
            }

            if ch in token_map:
                tokens.append(_Token(token_map[ch], ch))
                self._pos += 1
                continue

            raise ExpressionError(f"Invalid character: '{ch}'")

        tokens.append(_Token(_TokenType.EOF, ""))
        return tokens

    def _read_number(self) -> _Token:
        start = self._pos
        has_dot = False
        while self._pos < len(self._text):
            ch = self._text[self._pos]
            if ch == ".":
                if has_dot:
                    raise ExpressionError("Invalid number: multiple decimal points")
                has_dot = True
                self._pos += 1
            elif ch in "0123456789":
                self._pos += 1
            else:
                break
        value = self._text[start:self._pos]
        if value == ".":
            raise ExpressionError("Invalid number: lone decimal point")
        return _Token(_TokenType.NUMBER, value)


class _Parser:
    """
    Recursive descent parser for arithmetic expressions.
    Grammar:
        expr     → term (('+' | '-') term)*
        term     → unary (('*' | '/') unary)*
        unary    → ('-' | '+')? percent
        percent  → primary ('%')?
        primary  → NUMBER | '(' expr ')'
    """

    def __init__(self, tokens: List[_Token]):
        self._tokens = tokens
        self._pos = 0

    def parse(self) -> Decimal:
        result = self._expr()
        if self._current().type != _TokenType.EOF:
            raise ExpressionError("Unexpected token after expression end")
        return result

    def _current(self) -> _Token:
        return self._tokens[self._pos]

    def _advance(self) -> _Token:
        token = self._tokens[self._pos]
        self._pos += 1
        return token

    def _expect(self, token_type: _TokenType) -> _Token:
        token = self._current()
        if token.type != token_type:
            raise ExpressionError(
                f"Expected {token_type.value}, got '{token.value}'"
            )
        return self._advance()

    def _expr(self) -> Decimal:
        left = self._term()
        while self._current().type in (_TokenType.PLUS, _TokenType.MINUS):
            op = self._advance()
            right = self._term()
            if op.type == _TokenType.PLUS:
                left = left + right
            else:
                left = left - right
        return left

    def _term(self) -> Decimal:
        left = self._unary()
        while self._current().type in (_TokenType.MULTIPLY, _TokenType.DIVIDE):
            op = self._advance()
            right = self._unary()
            if op.type == _TokenType.MULTIPLY:
                left = left * right
            else:
                if right == 0:
                    raise ExpressionError("Division by zero")
                left = left / right
        return left

    def _unary(self) -> Decimal:
        if self._current().type == _TokenType.MINUS:
            self._advance()
            return -self._percent()
        if self._current().type == _TokenType.PLUS:
            self._advance()
        return self._percent()

    def _percent(self) -> Decimal:
        value = self._primary()
        if self._current().type == _TokenType.PERCENT:
            self._advance()
            value = value / Decimal("100")
        return value

    def _primary(self) -> Decimal:
        token = self._current()
        if token.type == _TokenType.NUMBER:
            self._advance()
            try:
                return Decimal(token.value)
            except InvalidOperation:
                raise ExpressionError(f"Invalid number: {token.value}")

        if token.type == _TokenType.LPAREN:
            self._advance()
            result = self._expr()
            self._expect(_TokenType.RPAREN)
            return result

        raise ExpressionError(f"Unexpected token: '{token.value}'")


def safe_evaluate(expression: str) -> Decimal:
    """
    Safely evaluate a mathematical expression string.

    Supports: +, -, *, /, %, parentheses, unary minus.
    Uses Decimal for precision. No eval() or exec().

    Raises ExpressionError for invalid/malicious input.
    """
    if not expression or not expression.strip():
        raise ExpressionError("Empty expression")

    # Reject anything that looks like code injection
    _DANGEROUS_PATTERNS = re.compile(
        r"(import|exec|eval|compile|open|__\w+__|lambda|def |class |print|sys\.|os\.)",
        re.IGNORECASE,
    )
    if _DANGEROUS_PATTERNS.search(expression):
        raise ExpressionError("Invalid expression: forbidden keyword detected")

    # Length sanity check
    if len(expression) > 500:
        raise ExpressionError("Expression too long")

    lexer = _Lexer(expression)
    tokens = lexer.tokenize()
    parser = _Parser(tokens)
    return parser.parse()


# ═══════════════════════════════════════════════════════════════════════
# GST / Tax Calculator
# ═══════════════════════════════════════════════════════════════════════

class GSTType(Enum):
    CGST_SGST = "CGST+SGST"
    IGST = "IGST"


@dataclass
class GSTResult:
    """Result of a GST calculation."""
    base_amount: Decimal
    gst_rate: Decimal
    gst_type: GSTType
    cgst: Decimal = Decimal("0")
    sgst: Decimal = Decimal("0")
    igst: Decimal = Decimal("0")
    total_gst: Decimal = Decimal("0")
    grand_total: Decimal = Decimal("0")


# Common GST rates in India
COMMON_GST_RATES = [
    Decimal("0"),
    Decimal("5"),
    Decimal("12"),
    Decimal("18"),
    Decimal("28"),
]


def calculate_gst_exclusive(
    base_amount: Decimal,
    gst_rate: Decimal,
    gst_type: GSTType = GSTType.CGST_SGST,
) -> GSTResult:
    """
    Calculate GST from a base (exclusive) amount.
    base_amount + GST = grand_total
    """
    _two = Decimal("2")
    _hundred = Decimal("100")

    total_gst = (base_amount * gst_rate / _hundred).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    grand_total = base_amount + total_gst

    result = GSTResult(
        base_amount=base_amount,
        gst_rate=gst_rate,
        gst_type=gst_type,
        total_gst=total_gst,
        grand_total=grand_total,
    )

    if gst_type == GSTType.IGST:
        result.igst = total_gst
    else:
        half = (total_gst / _two).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        result.cgst = half
        result.sgst = total_gst - half

    return result


def calculate_gst_inclusive(
    inclusive_amount: Decimal,
    gst_rate: Decimal,
    gst_type: GSTType = GSTType.CGST_SGST,
) -> GSTResult:
    """
    Extract GST from an inclusive amount.
    grand_total → base_amount + GST
    """
    _two = Decimal("2")
    _hundred = Decimal("100")

    base_amount = (
        inclusive_amount * _hundred / (_hundred + gst_rate)
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total_gst = inclusive_amount - base_amount

    result = GSTResult(
        base_amount=base_amount,
        gst_rate=gst_rate,
        gst_type=gst_type,
        total_gst=total_gst,
        grand_total=inclusive_amount,
    )

    if gst_type == GSTType.IGST:
        result.igst = total_gst
    else:
        half = (total_gst / _two).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        result.cgst = half
        result.sgst = total_gst - half

    return result


# ═══════════════════════════════════════════════════════════════════════
# Percentage Calculator
# ═══════════════════════════════════════════════════════════════════════

def percentage_of(percent: Decimal, value: Decimal) -> Decimal:
    """Calculate X% of Y."""
    return (percent * value / Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def percentage_increase(value: Decimal, percent: Decimal) -> Decimal:
    """Value increased by X%."""
    return (value * (Decimal("1") + percent / Decimal("100"))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def percentage_decrease(value: Decimal, percent: Decimal) -> Decimal:
    """Value decreased by X%."""
    return (value * (Decimal("1") - percent / Decimal("100"))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def percentage_difference(old_value: Decimal, new_value: Decimal) -> Decimal:
    """Percentage difference between old and new value."""
    if old_value == 0:
        raise ExpressionError("Cannot compute percentage difference from zero")
    return (
        (new_value - old_value) * Decimal("100") / old_value
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ═══════════════════════════════════════════════════════════════════════
# Discount Calculator
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class DiscountResult:
    original_price: Decimal
    discount_percent: Decimal
    discount_amount: Decimal
    final_price: Decimal


def calculate_discount(
    original_price: Decimal, discount_percent: Decimal
) -> DiscountResult:
    """Calculate discount from original price and discount %."""
    discount_amount = percentage_of(discount_percent, original_price)
    final_price = original_price - discount_amount
    return DiscountResult(
        original_price=original_price,
        discount_percent=discount_percent,
        discount_amount=discount_amount,
        final_price=final_price,
    )


def calculate_discount_reverse(
    original_price: Decimal, final_price: Decimal
) -> DiscountResult:
    """Determine discount % and amount from original and final price."""
    discount_amount = original_price - final_price
    if original_price == 0:
        raise ExpressionError("Original price cannot be zero")
    discount_percent = (
        discount_amount * Decimal("100") / original_price
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return DiscountResult(
        original_price=original_price,
        discount_percent=discount_percent,
        discount_amount=discount_amount.quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        ),
        final_price=final_price,
    )


# ═══════════════════════════════════════════════════════════════════════
# Profit & Margin Calculator
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class ProfitResult:
    cost_price: Decimal
    selling_price: Decimal
    profit: Decimal
    profit_percent: Decimal  # Based on cost
    margin_percent: Decimal  # Based on selling price


def calculate_profit(
    cost_price: Decimal, selling_price: Decimal
) -> ProfitResult:
    """
    Calculate profit, profit %, and margin %.

    Profit % = (Profit / Cost) × 100
    Margin % = (Profit / Selling) × 100
    """
    profit = selling_price - cost_price

    if cost_price == 0:
        profit_pct = Decimal("0")
    else:
        profit_pct = (profit * Decimal("100") / cost_price).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    if selling_price == 0:
        margin_pct = Decimal("0")
    else:
        margin_pct = (profit * Decimal("100") / selling_price).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    return ProfitResult(
        cost_price=cost_price,
        selling_price=selling_price,
        profit=profit.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        profit_percent=profit_pct,
        margin_percent=margin_pct,
    )


# ═══════════════════════════════════════════════════════════════════════
# Markup Calculator
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class MarkupResult:
    cost_price: Decimal
    markup_percent: Decimal
    selling_price: Decimal


def calculate_markup(
    cost_price: Decimal, markup_percent: Decimal
) -> MarkupResult:
    """Calculate selling price from cost and markup %."""
    selling = (
        cost_price * (Decimal("1") + markup_percent / Decimal("100"))
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return MarkupResult(
        cost_price=cost_price,
        markup_percent=markup_percent,
        selling_price=selling,
    )


# ═══════════════════════════════════════════════════════════════════════
# Unit Converter
# ═══════════════════════════════════════════════════════════════════════

class UnitCategory(Enum):
    LENGTH = "Length"
    AREA = "Area"
    WEIGHT = "Weight"
    VOLUME = "Volume"
    TIME = "Time"
    TEMPERATURE = "Temperature"


# Conversion factors to a base unit within each category.
# Length → metre, Area → sq.m, Weight → gram, Volume → litre, Time → second

_LENGTH_FACTORS: Dict[str, Decimal] = {
    "mm":   Decimal("0.001"),
    "cm":   Decimal("0.01"),
    "m":    Decimal("1"),
    "km":   Decimal("1000"),
    "inch": Decimal("0.0254"),
    "ft":   Decimal("0.3048"),
    "yard": Decimal("0.9144"),
}

_AREA_FACTORS: Dict[str, Decimal] = {
    "sq.mm":  Decimal("0.000001"),
    "sq.cm":  Decimal("0.0001"),
    "sq.m":   Decimal("1"),
    "sq.ft":  Decimal("0.09290304"),
    "sq.in":  Decimal("0.00064516"),
    "acre":   Decimal("4046.8564224"),
    "hectare": Decimal("10000"),
}

_WEIGHT_FACTORS: Dict[str, Decimal] = {
    "mg":  Decimal("0.001"),
    "g":   Decimal("1"),
    "kg":  Decimal("1000"),
    "ton": Decimal("1000000"),
}

_VOLUME_FACTORS: Dict[str, Decimal] = {
    "ml":     Decimal("0.001"),
    "litre":  Decimal("1"),
    "gallon": Decimal("3.785411784"),
}

_TIME_FACTORS: Dict[str, Decimal] = {
    "second": Decimal("1"),
    "minute": Decimal("60"),
    "hour":   Decimal("3600"),
    "day":    Decimal("86400"),
}

_UNIT_FACTORS: Dict[UnitCategory, Dict[str, Decimal]] = {
    UnitCategory.LENGTH: _LENGTH_FACTORS,
    UnitCategory.AREA: _AREA_FACTORS,
    UnitCategory.WEIGHT: _WEIGHT_FACTORS,
    UnitCategory.VOLUME: _VOLUME_FACTORS,
    UnitCategory.TIME: _TIME_FACTORS,
}


def get_units_for_category(category: UnitCategory) -> List[str]:
    """Return the list of unit names for a given category."""
    if category == UnitCategory.TEMPERATURE:
        return ["Celsius", "Fahrenheit", "Kelvin"]
    return list(_UNIT_FACTORS.get(category, {}).keys())


def convert_units(
    value: Decimal,
    from_unit: str,
    to_unit: str,
    category: UnitCategory,
) -> Decimal:
    """
    Convert a value between units within the same category.
    Returns the converted value with up to 6 decimal places.
    """
    if category == UnitCategory.TEMPERATURE:
        return _convert_temperature(value, from_unit, to_unit)

    factors = _UNIT_FACTORS.get(category)
    if factors is None:
        raise ExpressionError(f"Unknown unit category: {category}")

    from_factor = factors.get(from_unit)
    to_factor = factors.get(to_unit)

    if from_factor is None:
        raise ExpressionError(f"Unknown unit: {from_unit}")
    if to_factor is None:
        raise ExpressionError(f"Unknown unit: {to_unit}")

    # Convert: value_in_base = value * from_factor
    # result = value_in_base / to_factor
    result = value * from_factor / to_factor
    return result.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


def _convert_temperature(
    value: Decimal, from_unit: str, to_unit: str
) -> Decimal:
    """Handle temperature conversions (non-linear)."""
    # Normalize to Celsius first
    if from_unit == "Celsius":
        celsius = value
    elif from_unit == "Fahrenheit":
        celsius = (value - Decimal("32")) * Decimal("5") / Decimal("9")
    elif from_unit == "Kelvin":
        celsius = value - Decimal("273.15")
    else:
        raise ExpressionError(f"Unknown temperature unit: {from_unit}")

    # Convert from Celsius to target
    if to_unit == "Celsius":
        result = celsius
    elif to_unit == "Fahrenheit":
        result = celsius * Decimal("9") / Decimal("5") + Decimal("32")
    elif to_unit == "Kelvin":
        result = celsius + Decimal("273.15")
    else:
        raise ExpressionError(f"Unknown temperature unit: {to_unit}")

    return result.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
