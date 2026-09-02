"""
ZenithX ERP — Logging & Validator Tests
"""

from __future__ import annotations

import logging
from io import StringIO

import pytest

from app.logging.formatters import ColoredFormatter, JsonFormatter
from app.utils.validators import (
    calculate_password_strength,
    validate_email,
    validate_gstin,
    validate_ifsc,
    validate_pan,
    validate_password,
    validate_phone,
    validate_pincode,
    validate_username,
)


class TestJsonFormatter:
    """Tests for the JSON log formatter."""

    def test_format_produces_valid_json(self):
        import json

        formatter = JsonFormatter()
        record = logging.LogRecord(
            name="app.test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="Test message",
            args=(),
            exc_info=None,
        )
        output = formatter.format(record)
        parsed = json.loads(output)
        assert parsed["level"] == "INFO"
        assert parsed["message"] == "Test message"
        assert "timestamp" in parsed

    def test_format_includes_exception(self):
        import json

        formatter = JsonFormatter()
        try:
            raise ValueError("test error")
        except ValueError:
            import sys
            exc_info = sys.exc_info()

        record = logging.LogRecord(
            name="app.test", level=logging.ERROR,
            pathname="test.py", lineno=1,
            msg="Error occurred", args=(), exc_info=exc_info,
        )
        output = formatter.format(record)
        parsed = json.loads(output)
        assert "exception" in parsed
        assert parsed["exception"]["type"] == "ValueError"


class TestColoredFormatter:
    """Tests for the colored console formatter."""

    def test_format_without_colors(self):
        formatter = ColoredFormatter(use_colors=False)
        record = logging.LogRecord(
            name="app.test", level=logging.INFO,
            pathname="test.py", lineno=1,
            msg="Test message", args=(), exc_info=None,
        )
        output = formatter.format(record)
        assert "INFO" in output
        assert "Test message" in output
        assert "\033[" not in output  # No ANSI codes


class TestValidators:
    """Tests for input validation functions."""

    # ── Email ───────────────────────────────────────────────────────────

    def test_valid_email(self):
        ok, err = validate_email("user@example.com")
        assert ok is True
        assert err is None

    def test_invalid_email(self):
        ok, err = validate_email("not-an-email")
        assert ok is False
        assert err is not None

    def test_empty_email(self):
        ok, err = validate_email("")
        assert ok is False

    # ── Username ────────────────────────────────────────────────────────

    def test_valid_username(self):
        ok, err = validate_username("john_doe")
        assert ok is True

    def test_username_too_short(self):
        ok, err = validate_username("ab")
        assert ok is False

    def test_username_invalid_start(self):
        ok, err = validate_username("123user")
        assert ok is False

    # ── Password ────────────────────────────────────────────────────────

    def test_valid_password(self):
        ok, err = validate_password("Str0ng!Pass")
        assert ok is True

    def test_password_too_short(self):
        ok, err = validate_password("Ab1!")
        assert ok is False

    def test_password_no_uppercase(self):
        ok, err = validate_password("weakpass1!")
        assert ok is False

    def test_password_strength(self):
        assert calculate_password_strength("") == 0
        assert calculate_password_strength("abc") == 0
        assert calculate_password_strength("abcdefgh") == 1
        assert calculate_password_strength("Abcdefgh") >= 2
        assert calculate_password_strength("Abcdefgh1!") == 4

    # ── Phone ───────────────────────────────────────────────────────────

    def test_valid_phone(self):
        ok, err = validate_phone("+919876543210")
        assert ok is True

    def test_invalid_phone(self):
        ok, err = validate_phone("abc")
        assert ok is False

    # ── GSTIN ───────────────────────────────────────────────────────────

    def test_valid_gstin(self):
        ok, err = validate_gstin("29ABCDE1234F1Z5")
        assert ok is True

    def test_invalid_gstin_length(self):
        ok, err = validate_gstin("29ABCDE1234")
        assert ok is False

    def test_invalid_gstin_state_code(self):
        ok, err = validate_gstin("99ABCDE1234F1Z5")
        assert ok is False

    # ── PAN ─────────────────────────────────────────────────────────────

    def test_valid_pan(self):
        ok, err = validate_pan("ABCDE1234F")
        assert ok is True

    def test_invalid_pan(self):
        ok, err = validate_pan("12345ABCDE")
        assert ok is False

    # ── IFSC ────────────────────────────────────────────────────────────

    def test_valid_ifsc(self):
        ok, err = validate_ifsc("SBIN0001234")
        assert ok is True

    def test_invalid_ifsc(self):
        ok, err = validate_ifsc("INVALID")
        assert ok is False

    # ── Pincode ─────────────────────────────────────────────────────────

    def test_valid_pincode(self):
        ok, err = validate_pincode("560001")
        assert ok is True

    def test_invalid_pincode(self):
        ok, err = validate_pincode("012345")  # Starts with 0
        assert ok is False
