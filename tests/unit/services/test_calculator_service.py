"""
ZenithX ERP — Calculator Service Unit Tests

Comprehensive tests for:
- Safe expression parser (arithmetic, parentheses, safety)
- GST calculations (exclusive, inclusive, CGST/SGST, IGST)
- Percentage (of, increase, decrease)
- Discount
- Profit & Margin (correctly distinguished)
- Markup
- Unit conversions (length, area, weight, volume, time, temperature)
"""

import pytest
from decimal import Decimal

from app.services.calculator_service import (
    ExpressionError,
    GSTType,
    UnitCategory,
    calculate_discount,
    calculate_discount_reverse,
    calculate_gst_exclusive,
    calculate_gst_inclusive,
    calculate_markup,
    calculate_profit,
    convert_units,
    get_units_for_category,
    percentage_decrease,
    percentage_difference,
    percentage_increase,
    percentage_of,
    safe_evaluate,
)


# ═══════════════════════════════════════════════════════════════════════
# Safe Expression Parser
# ═══════════════════════════════════════════════════════════════════════

class TestSafeEvaluate:

    def test_addition(self):
        assert safe_evaluate("2 + 2") == Decimal("4")

    def test_subtraction(self):
        assert safe_evaluate("10 - 3") == Decimal("7")

    def test_multiplication(self):
        assert safe_evaluate("10 × 5") == Decimal("50")

    def test_multiplication_ascii(self):
        assert safe_evaluate("10 * 5") == Decimal("50")

    def test_division(self):
        assert safe_evaluate("100 / 4") == Decimal("25")

    def test_division_unicode(self):
        assert safe_evaluate("100 ÷ 4") == Decimal("25")

    def test_parentheses(self):
        assert safe_evaluate("(100 + 50) × 2") == Decimal("300")

    def test_nested_parentheses(self):
        assert safe_evaluate("((2 + 3) * (4 + 1))") == Decimal("25")

    def test_decimal_numbers(self):
        assert safe_evaluate("10.5 + 20.3") == Decimal("30.8")

    def test_unary_minus(self):
        assert safe_evaluate("-5 + 10") == Decimal("5")

    def test_percent_operator(self):
        # 50% = 0.50
        assert safe_evaluate("50%") == Decimal("0.50")

    def test_complex_expression(self):
        assert safe_evaluate("10 + 20 * 3") == Decimal("70")

    def test_division_by_zero(self):
        with pytest.raises(ExpressionError, match="Division by zero"):
            safe_evaluate("10 / 0")

    def test_empty_expression(self):
        with pytest.raises(ExpressionError, match="Empty expression"):
            safe_evaluate("")

    def test_whitespace_only(self):
        with pytest.raises(ExpressionError, match="Empty expression"):
            safe_evaluate("   ")

    def test_invalid_character(self):
        with pytest.raises(ExpressionError, match="Invalid character"):
            safe_evaluate("10 + abc")

    def test_reject_import_injection(self):
        with pytest.raises(ExpressionError, match="forbidden keyword"):
            safe_evaluate("import os")

    def test_reject_eval_injection(self):
        with pytest.raises(ExpressionError, match="forbidden keyword"):
            safe_evaluate("eval('1+1')")

    def test_reject_exec_injection(self):
        with pytest.raises(ExpressionError, match="forbidden keyword"):
            safe_evaluate("exec('print(1)')")

    def test_reject_dunder_injection(self):
        with pytest.raises(ExpressionError, match="forbidden keyword"):
            safe_evaluate("__import__('os')")

    def test_reject_too_long(self):
        with pytest.raises(ExpressionError, match="Expression too long"):
            safe_evaluate("1+" * 300)

    def test_mismatched_parentheses(self):
        with pytest.raises(ExpressionError):
            safe_evaluate("(10 + 5")

    def test_returns_decimal_type(self):
        result = safe_evaluate("10 + 20")
        assert isinstance(result, Decimal)

    def test_financial_precision(self):
        # 0.1 + 0.2 must NOT produce float imprecision
        result = safe_evaluate("0.1 + 0.2")
        assert result == Decimal("0.3")

    def test_large_numbers(self):
        result = safe_evaluate("999999999 + 1")
        assert result == Decimal("1000000000")


# ═══════════════════════════════════════════════════════════════════════
# GST Calculator
# ═══════════════════════════════════════════════════════════════════════

class TestGSTCalculator:

    def test_exclusive_18_cgst_sgst(self):
        r = calculate_gst_exclusive(
            Decimal("10000"), Decimal("18"), GSTType.CGST_SGST
        )
        assert r.base_amount == Decimal("10000")
        assert r.total_gst == Decimal("1800.00")
        assert r.cgst == Decimal("900.00")
        assert r.sgst == Decimal("900.00")
        assert r.igst == Decimal("0")
        assert r.grand_total == Decimal("11800.00")

    def test_exclusive_18_igst(self):
        r = calculate_gst_exclusive(
            Decimal("10000"), Decimal("18"), GSTType.IGST
        )
        assert r.igst == Decimal("1800.00")
        assert r.cgst == Decimal("0")
        assert r.sgst == Decimal("0")
        assert r.grand_total == Decimal("11800.00")

    def test_exclusive_5_percent(self):
        r = calculate_gst_exclusive(
            Decimal("10000"), Decimal("5"), GSTType.CGST_SGST
        )
        assert r.total_gst == Decimal("500.00")
        assert r.cgst == Decimal("250.00")
        assert r.sgst == Decimal("250.00")

    def test_exclusive_28_percent(self):
        r = calculate_gst_exclusive(
            Decimal("10000"), Decimal("28"), GSTType.CGST_SGST
        )
        assert r.total_gst == Decimal("2800.00")
        assert r.grand_total == Decimal("12800.00")

    def test_exclusive_zero_percent(self):
        r = calculate_gst_exclusive(
            Decimal("10000"), Decimal("0"), GSTType.CGST_SGST
        )
        assert r.total_gst == Decimal("0.00")
        assert r.grand_total == Decimal("10000.00")

    def test_inclusive_18_cgst_sgst(self):
        r = calculate_gst_inclusive(
            Decimal("11800"), Decimal("18"), GSTType.CGST_SGST
        )
        assert r.base_amount == Decimal("10000.00")
        assert r.total_gst == Decimal("1800.00")
        assert r.cgst == Decimal("900.00")
        assert r.sgst == Decimal("900.00")
        assert r.grand_total == Decimal("11800")

    def test_inclusive_18_igst(self):
        r = calculate_gst_inclusive(
            Decimal("11800"), Decimal("18"), GSTType.IGST
        )
        assert r.base_amount == Decimal("10000.00")
        assert r.igst == Decimal("1800.00")

    def test_inclusive_12_percent(self):
        r = calculate_gst_inclusive(
            Decimal("11200"), Decimal("12"), GSTType.CGST_SGST
        )
        assert r.base_amount == Decimal("10000.00")
        assert r.total_gst == Decimal("1200.00")


# ═══════════════════════════════════════════════════════════════════════
# Percentage Calculator
# ═══════════════════════════════════════════════════════════════════════

class TestPercentageCalculator:

    def test_percentage_of(self):
        assert percentage_of(Decimal("18"), Decimal("10000")) == Decimal("1800.00")

    def test_percentage_of_small(self):
        assert percentage_of(Decimal("5"), Decimal("200")) == Decimal("10.00")

    def test_percentage_increase(self):
        assert percentage_increase(
            Decimal("10000"), Decimal("18")
        ) == Decimal("11800.00")

    def test_percentage_decrease(self):
        assert percentage_decrease(
            Decimal("10000"), Decimal("18")
        ) == Decimal("8200.00")

    def test_percentage_difference(self):
        assert percentage_difference(
            Decimal("100"), Decimal("125")
        ) == Decimal("25.00")

    def test_percentage_difference_from_zero(self):
        with pytest.raises(ExpressionError):
            percentage_difference(Decimal("0"), Decimal("100"))


# ═══════════════════════════════════════════════════════════════════════
# Discount Calculator
# ═══════════════════════════════════════════════════════════════════════

class TestDiscountCalculator:

    def test_discount(self):
        r = calculate_discount(Decimal("10000"), Decimal("10"))
        assert r.discount_amount == Decimal("1000.00")
        assert r.final_price == Decimal("9000.00")

    def test_zero_discount(self):
        r = calculate_discount(Decimal("5000"), Decimal("0"))
        assert r.final_price == Decimal("5000.00")

    def test_full_discount(self):
        r = calculate_discount(Decimal("5000"), Decimal("100"))
        assert r.final_price == Decimal("0.00")

    def test_discount_reverse(self):
        r = calculate_discount_reverse(Decimal("10000"), Decimal("9000"))
        assert r.discount_percent == Decimal("10.00")
        assert r.discount_amount == Decimal("1000.00")


# ═══════════════════════════════════════════════════════════════════════
# Profit & Margin Calculator
# ═══════════════════════════════════════════════════════════════════════

class TestProfitCalculator:

    def test_profit_and_margin_distinguished(self):
        """
        Profit % = (Profit / Cost) × 100 = 25%
        Margin % = (Profit / Selling) × 100 = 20%
        They are NOT the same.
        """
        r = calculate_profit(Decimal("100"), Decimal("125"))
        assert r.profit == Decimal("25.00")
        assert r.profit_percent == Decimal("25.00")
        assert r.margin_percent == Decimal("20.00")

    def test_loss(self):
        r = calculate_profit(Decimal("100"), Decimal("80"))
        assert r.profit == Decimal("-20.00")
        assert r.profit_percent == Decimal("-20.00")

    def test_zero_cost(self):
        r = calculate_profit(Decimal("0"), Decimal("100"))
        assert r.profit_percent == Decimal("0")


# ═══════════════════════════════════════════════════════════════════════
# Markup Calculator
# ═══════════════════════════════════════════════════════════════════════

class TestMarkupCalculator:

    def test_markup(self):
        r = calculate_markup(Decimal("100"), Decimal("25"))
        assert r.selling_price == Decimal("125.00")

    def test_zero_markup(self):
        r = calculate_markup(Decimal("100"), Decimal("0"))
        assert r.selling_price == Decimal("100.00")


# ═══════════════════════════════════════════════════════════════════════
# Unit Converter
# ═══════════════════════════════════════════════════════════════════════

class TestUnitConverter:

    def test_meter_to_cm(self):
        r = convert_units(Decimal("1"), "m", "cm", UnitCategory.LENGTH)
        assert r == Decimal("100.000000")

    def test_foot_to_inch(self):
        r = convert_units(Decimal("1"), "ft", "inch", UnitCategory.LENGTH)
        assert r == Decimal("12.000000")

    def test_km_to_meter(self):
        r = convert_units(Decimal("1"), "km", "m", UnitCategory.LENGTH)
        assert r == Decimal("1000.000000")

    def test_kg_to_gram(self):
        r = convert_units(Decimal("1"), "kg", "g", UnitCategory.WEIGHT)
        assert r == Decimal("1000.000000")

    def test_ton_to_kg(self):
        r = convert_units(Decimal("1"), "ton", "kg", UnitCategory.WEIGHT)
        assert r == Decimal("1000.000000")

    def test_litre_to_ml(self):
        r = convert_units(Decimal("1"), "litre", "ml", UnitCategory.VOLUME)
        assert r == Decimal("1000.000000")

    def test_hour_to_minute(self):
        r = convert_units(Decimal("1"), "hour", "minute", UnitCategory.TIME)
        assert r == Decimal("60.000000")

    def test_celsius_to_fahrenheit(self):
        r = convert_units(
            Decimal("100"), "Celsius", "Fahrenheit", UnitCategory.TEMPERATURE
        )
        assert r == Decimal("212.000000")

    def test_fahrenheit_to_celsius(self):
        r = convert_units(
            Decimal("32"), "Fahrenheit", "Celsius", UnitCategory.TEMPERATURE
        )
        assert r == Decimal("0.000000")

    def test_celsius_to_kelvin(self):
        r = convert_units(
            Decimal("0"), "Celsius", "Kelvin", UnitCategory.TEMPERATURE
        )
        assert r == Decimal("273.150000")

    def test_sqft_to_sqm(self):
        r = convert_units(Decimal("1"), "sq.ft", "sq.m", UnitCategory.AREA)
        # 1 sq.ft ≈ 0.092903 sq.m
        assert abs(r - Decimal("0.092903")) < Decimal("0.000001")

    def test_get_units_for_category(self):
        units = get_units_for_category(UnitCategory.LENGTH)
        assert "m" in units
        assert "cm" in units
        assert "ft" in units

    def test_temperature_units(self):
        units = get_units_for_category(UnitCategory.TEMPERATURE)
        assert "Celsius" in units
        assert "Fahrenheit" in units
        assert "Kelvin" in units

    def test_unknown_unit(self):
        with pytest.raises(ExpressionError, match="Unknown unit"):
            convert_units(Decimal("1"), "foo", "m", UnitCategory.LENGTH)

    def test_same_unit(self):
        r = convert_units(Decimal("42"), "m", "m", UnitCategory.LENGTH)
        assert r == Decimal("42.000000")
