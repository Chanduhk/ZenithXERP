"""
ZenithX ERP — Currency Rate Service Unit Tests

Tests with MOCKED API responses (no real network calls).
Covers: valid conversion, HTTP errors, timeouts, malformed JSON,
missing currencies, cache hit/miss, stale cache, manual refresh.
"""

import json
import pytest
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from unittest.mock import MagicMock, patch

from app.services.currency_rate_service import (
    CurrencyRateError,
    CurrencyRateService,
    PROVIDER_NAME,
    RateCache,
)


# ═══════════════════════════════════════════════════════════════════════
# Fixtures
# ═══════════════════════════════════════════════════════════════════════

MOCK_LATEST_RESPONSE = json.dumps({
    "base": "USD",
    "date": "2026-08-16",
    "rates": {
        "INR": 83.5,
        "EUR": 0.92,
        "GBP": 0.79,
        "JPY": 149.8,
        "AUD": 1.55,
    }
}).encode("utf-8")

MOCK_CURRENCIES_RESPONSE = json.dumps({
    "INR": "Indian Rupee",
    "USD": "US Dollar",
    "EUR": "Euro",
    "GBP": "British Pound",
}).encode("utf-8")


def _make_mock_response(body: bytes, status: int = 200):
    """Create a mock urllib response object."""
    mock = MagicMock()
    mock.status = status
    mock.read.return_value = body
    mock.__enter__ = MagicMock(return_value=mock)
    mock.__exit__ = MagicMock(return_value=False)
    return mock


@pytest.fixture
def service():
    return CurrencyRateService(timeout=5, cache_ttl=3600)


# ═══════════════════════════════════════════════════════════════════════
# Valid Conversion
# ═══════════════════════════════════════════════════════════════════════

class TestValidConversion:

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_convert_usd_to_inr(self, mock_urlopen, service):
        mock_urlopen.return_value = _make_mock_response(MOCK_LATEST_RESPONSE)

        result = service.convert(Decimal("100"), "USD", "INR")

        assert result.from_currency == "USD"
        assert result.to_currency == "INR"
        assert result.from_amount == Decimal("100")
        assert result.rate == Decimal("83.5")
        assert result.converted_amount == Decimal("8350.00")
        assert result.source == PROVIDER_NAME
        assert result.is_cached is False

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_same_currency_no_api_call(self, mock_urlopen, service):
        result = service.convert(Decimal("100"), "USD", "USD")
        assert result.rate == Decimal("1")
        assert result.converted_amount == Decimal("100")
        mock_urlopen.assert_not_called()

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_result_is_decimal(self, mock_urlopen, service):
        mock_urlopen.return_value = _make_mock_response(MOCK_LATEST_RESPONSE)
        result = service.convert(Decimal("100"), "USD", "EUR")
        assert isinstance(result.converted_amount, Decimal)
        assert isinstance(result.rate, Decimal)


# ═══════════════════════════════════════════════════════════════════════
# Error Handling
# ═══════════════════════════════════════════════════════════════════════

class TestErrorHandling:

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_http_500_error(self, mock_urlopen, service):
        import urllib.error
        mock_urlopen.side_effect = urllib.error.HTTPError(
            "url", 500, "Internal Server Error", {}, None
        )
        with pytest.raises(CurrencyRateError, match="HTTP error 500"):
            service.convert(Decimal("100"), "USD", "INR")

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_timeout(self, mock_urlopen, service):
        mock_urlopen.side_effect = TimeoutError("Connection timed out")
        with pytest.raises(CurrencyRateError, match="timed out"):
            service.convert(Decimal("100"), "USD", "INR")

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_dns_failure(self, mock_urlopen, service):
        import urllib.error
        mock_urlopen.side_effect = urllib.error.URLError("Name resolution failed")
        with pytest.raises(CurrencyRateError, match="Unable to reach"):
            service.convert(Decimal("100"), "USD", "INR")

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_malformed_json(self, mock_urlopen, service):
        mock_urlopen.return_value = _make_mock_response(b"not json")
        with pytest.raises(CurrencyRateError, match="Invalid JSON"):
            service.convert(Decimal("100"), "USD", "INR")

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_missing_rates_field(self, mock_urlopen, service):
        response = json.dumps({"base": "USD"}).encode("utf-8")
        mock_urlopen.return_value = _make_mock_response(response)
        with pytest.raises(CurrencyRateError, match="missing 'rates'"):
            service.convert(Decimal("100"), "USD", "INR")

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_missing_target_currency(self, mock_urlopen, service):
        response = json.dumps({
            "base": "USD",
            "rates": {"EUR": 0.92}
        }).encode("utf-8")
        mock_urlopen.return_value = _make_mock_response(response)
        with pytest.raises(CurrencyRateError, match="not found"):
            service.convert(Decimal("100"), "USD", "XYZ")


# ═══════════════════════════════════════════════════════════════════════
# Caching
# ═══════════════════════════════════════════════════════════════════════

class TestCaching:

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_cache_hit_no_second_api_call(self, mock_urlopen, service):
        mock_urlopen.return_value = _make_mock_response(MOCK_LATEST_RESPONSE)

        # First call fetches from API
        service.convert(Decimal("100"), "USD", "INR")
        assert mock_urlopen.call_count == 1

        # Second call uses cache
        mock_urlopen.return_value = _make_mock_response(MOCK_LATEST_RESPONSE)
        result = service.convert(Decimal("200"), "USD", "INR")
        assert mock_urlopen.call_count == 1  # No additional call
        assert result.is_cached is True

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_stale_cache_triggers_refresh(self, mock_urlopen, service):
        mock_urlopen.return_value = _make_mock_response(MOCK_LATEST_RESPONSE)

        # Populate cache
        service.convert(Decimal("100"), "USD", "INR")

        # Make cache stale
        cache = service._cache["USD"]
        cache.fetched_at = datetime.now(timezone.utc) - timedelta(hours=2)

        # Next call should fetch again
        mock_urlopen.return_value = _make_mock_response(MOCK_LATEST_RESPONSE)
        service.convert(Decimal("100"), "USD", "INR")
        assert mock_urlopen.call_count == 2

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_force_refresh_bypasses_cache(self, mock_urlopen, service):
        mock_urlopen.return_value = _make_mock_response(MOCK_LATEST_RESPONSE)

        # Populate cache
        service.convert(Decimal("100"), "USD", "INR")

        # Force refresh
        mock_urlopen.return_value = _make_mock_response(MOCK_LATEST_RESPONSE)
        service.convert(Decimal("100"), "USD", "INR", force_refresh=True)
        assert mock_urlopen.call_count == 2

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_offline_fallback_to_stale_cache(self, mock_urlopen, service):
        # First: populate cache successfully
        mock_urlopen.return_value = _make_mock_response(MOCK_LATEST_RESPONSE)
        service.convert(Decimal("100"), "USD", "INR")

        # Make cache stale
        cache = service._cache["USD"]
        cache.fetched_at = datetime.now(timezone.utc) - timedelta(hours=2)

        # Now simulate network failure
        import urllib.error
        mock_urlopen.side_effect = urllib.error.URLError("No internet")

        # Should still work using stale cache
        result = service.convert(Decimal("100"), "USD", "INR")
        assert result.is_cached is True
        assert result.converted_amount == Decimal("8350.00")


# ═══════════════════════════════════════════════════════════════════════
# Currency List
# ═══════════════════════════════════════════════════════════════════════

class TestCurrencyList:

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_get_available_currencies(self, mock_urlopen, service):
        mock_urlopen.return_value = _make_mock_response(MOCK_CURRENCIES_RESPONSE)
        currencies = service.get_available_currencies()
        assert len(currencies) == 4
        codes = [c.code for c in currencies]
        assert "USD" in codes
        assert "INR" in codes

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_currencies_cached_after_first_call(self, mock_urlopen, service):
        mock_urlopen.return_value = _make_mock_response(MOCK_CURRENCIES_RESPONSE)
        service.get_available_currencies()
        service.get_available_currencies()
        # Only one API call
        assert mock_urlopen.call_count == 1

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_fallback_currencies_on_failure(self, mock_urlopen, service):
        import urllib.error
        mock_urlopen.side_effect = urllib.error.URLError("offline")
        currencies = service.get_available_currencies()
        # Should return fallback list
        assert len(currencies) > 0
        codes = [c.code for c in currencies]
        assert "INR" in codes
        assert "USD" in codes


# ═══════════════════════════════════════════════════════════════════════
# Cache Timestamp
# ═══════════════════════════════════════════════════════════════════════

class TestCacheTimestamp:

    @patch("app.services.currency_rate_service.urllib.request.urlopen")
    def test_cache_timestamp_after_fetch(self, mock_urlopen, service):
        mock_urlopen.return_value = _make_mock_response(MOCK_LATEST_RESPONSE)
        service.convert(Decimal("100"), "USD", "INR")
        ts = service.get_cache_timestamp("USD")
        assert ts is not None
        assert isinstance(ts, datetime)

    def test_no_cache_timestamp(self, service):
        ts = service.get_cache_timestamp("USD")
        assert ts is None
