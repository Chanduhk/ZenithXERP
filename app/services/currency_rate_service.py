"""
ZenithX ERP — Currency Rate Service

Fetches live exchange rates from the Frankfurter API (ECB data).
Implements in-memory caching with timestamp tracking and offline fallback.
Uses Python stdlib urllib — no external HTTP dependencies.
"""

from __future__ import annotations

import json
import logging
import threading
import urllib.request
import urllib.error
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════════
# Constants
# ═══════════════════════════════════════════════════════════════════════

FRANKFURTER_BASE_URL = "https://api.frankfurter.dev/v1"
DEFAULT_TIMEOUT_SECONDS = 10
DEFAULT_CACHE_TTL_SECONDS = 3600  # 1 hour

PROVIDER_NAME = "European Central Bank (via Frankfurter)"


# ═══════════════════════════════════════════════════════════════════════
# ISO 4217 Currency Metadata (subset — the API provides the full list)
# ═══════════════════════════════════════════════════════════════════════

_CURRENCY_SYMBOLS: Dict[str, str] = {
    "INR": "₹", "USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥",
    "CNY": "¥", "AUD": "A$", "CAD": "C$", "CHF": "Fr", "SGD": "S$",
    "AED": "د.إ", "SAR": "﷼", "KRW": "₩", "THB": "฿", "MYR": "RM",
    "IDR": "Rp", "PHP": "₱", "BRL": "R$", "ZAR": "R", "TRY": "₺",
    "RUB": "₽", "SEK": "kr", "NOK": "kr", "DKK": "kr", "PLN": "zł",
    "HUF": "Ft", "CZK": "Kč", "MXN": "$", "NZD": "NZ$", "HKD": "HK$",
    "TWD": "NT$", "BGN": "лв", "HRK": "kn", "ISK": "kr", "RON": "lei",
}


@dataclass
class CurrencyInfo:
    """Metadata for a currency."""
    code: str
    name: str
    symbol: str = ""


@dataclass
class ExchangeRateResult:
    """Result of a currency conversion."""
    from_currency: str
    to_currency: str
    from_amount: Decimal
    rate: Decimal
    converted_amount: Decimal
    source: str
    timestamp: datetime
    is_cached: bool = False


@dataclass
class RateCache:
    """Cached exchange rate data."""
    base_currency: str
    rates: Dict[str, Decimal]
    fetched_at: datetime
    source: str = PROVIDER_NAME


class CurrencyRateError(Exception):
    """Raised when currency rate operations fail."""
    pass


# ═══════════════════════════════════════════════════════════════════════
# Service
# ═══════════════════════════════════════════════════════════════════════

class CurrencyRateService:
    """
    Fetches and caches exchange rates from the Frankfurter API.

    Thread-safe. Designed to be called from AsyncTaskManager workers.
    The cache is shared — a single fetch populates rates for all currencies
    relative to a base currency.
    """

    def __init__(
        self,
        timeout: int = DEFAULT_TIMEOUT_SECONDS,
        cache_ttl: int = DEFAULT_CACHE_TTL_SECONDS,
    ):
        self._timeout = timeout
        self._cache_ttl = cache_ttl
        self._cache: Dict[str, RateCache] = {}  # keyed by base currency
        self._lock = threading.Lock()
        self._available_currencies: Optional[List[CurrencyInfo]] = None

    # ── Public API ──────────────────────────────────────────────────

    def get_available_currencies(self) -> List[CurrencyInfo]:
        """
        Return the list of supported currencies.
        Fetches from API on first call, then caches in memory.
        """
        if self._available_currencies is not None:
            return self._available_currencies

        try:
            url = f"{FRANKFURTER_BASE_URL}/currencies"
            data = self._http_get(url)
            currencies = []
            for code, name in sorted(data.items()):
                symbol = _CURRENCY_SYMBOLS.get(code, "")
                currencies.append(CurrencyInfo(code=code, name=name, symbol=symbol))
            self._available_currencies = currencies
            logger.info("Loaded %d currencies from Frankfurter API.", len(currencies))
            return currencies
        except Exception as e:
            logger.warning("Failed to fetch currency list: %s. Using fallback.", e)
            return self._fallback_currency_list()

    def convert(
        self,
        amount: Decimal,
        from_currency: str,
        to_currency: str,
        force_refresh: bool = False,
    ) -> ExchangeRateResult:
        """
        Convert an amount between currencies.

        Uses cached rates if fresh. Fetches from API if cache is stale
        or force_refresh is True.

        Raises CurrencyRateError on failure with no cached fallback.
        """
        from_currency = from_currency.upper()
        to_currency = to_currency.upper()

        if from_currency == to_currency:
            return ExchangeRateResult(
                from_currency=from_currency,
                to_currency=to_currency,
                from_amount=amount,
                rate=Decimal("1"),
                converted_amount=amount,
                source=PROVIDER_NAME,
                timestamp=datetime.now(timezone.utc),
                is_cached=False,
            )

        # Try to use cache first
        cache = self._get_cache(from_currency)
        is_cached = False

        if cache is not None and not force_refresh and self._is_cache_fresh(cache):
            is_cached = True
        else:
            # Fetch fresh rates
            try:
                self._fetch_rates(from_currency)
                cache = self._get_cache(from_currency)
                is_cached = False
            except CurrencyRateError:
                # Fall back to stale cache if available
                if cache is not None:
                    logger.warning(
                        "Using stale cached rate for %s→%s from %s.",
                        from_currency, to_currency, cache.fetched_at.isoformat(),
                    )
                    is_cached = True
                else:
                    raise

        if cache is None:
            raise CurrencyRateError(
                f"No exchange rate data available for {from_currency}."
            )

        rate = cache.rates.get(to_currency)
        if rate is None:
            raise CurrencyRateError(
                f"Currency {to_currency} not found in rate data."
            )

        converted = (amount * rate).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

        return ExchangeRateResult(
            from_currency=from_currency,
            to_currency=to_currency,
            from_amount=amount,
            rate=rate,
            converted_amount=converted,
            source=cache.source,
            timestamp=cache.fetched_at,
            is_cached=is_cached,
        )

    def refresh_rates(self, base_currency: str = "USD") -> None:
        """Force a fresh fetch of rates for the given base currency."""
        self._fetch_rates(base_currency.upper())

    def get_cache_timestamp(self, base_currency: str) -> Optional[datetime]:
        """Return the timestamp of the cached rates, or None if not cached."""
        cache = self._get_cache(base_currency.upper())
        return cache.fetched_at if cache else None

    # ── Internal ────────────────────────────────────────────────────

    def _get_cache(self, base_currency: str) -> Optional[RateCache]:
        with self._lock:
            return self._cache.get(base_currency)

    def _is_cache_fresh(self, cache: RateCache) -> bool:
        elapsed = (datetime.now(timezone.utc) - cache.fetched_at).total_seconds()
        return elapsed < self._cache_ttl

    def _fetch_rates(self, base_currency: str) -> None:
        """Fetch latest rates from Frankfurter API."""
        url = f"{FRANKFURTER_BASE_URL}/latest?base={base_currency}"
        try:
            data = self._http_get(url)
        except Exception as e:
            raise CurrencyRateError(str(e)) from e

        # Validate response structure
        if not isinstance(data, dict):
            raise CurrencyRateError("Invalid API response: expected JSON object")

        rates_raw = data.get("rates")
        if not isinstance(rates_raw, dict):
            raise CurrencyRateError("Invalid API response: missing 'rates' field")

        response_base = data.get("base", base_currency)
        if response_base != base_currency:
            raise CurrencyRateError(
                f"API returned base '{response_base}', expected '{base_currency}'"
            )

        rates: Dict[str, Decimal] = {}
        for code, value in rates_raw.items():
            try:
                rate = Decimal(str(value))
                if rate <= 0:
                    logger.warning("Skipping non-positive rate for %s: %s", code, value)
                    continue
                rates[code] = rate
            except Exception:
                logger.warning("Skipping invalid rate for %s: %s", code, value)

        cache = RateCache(
            base_currency=base_currency,
            rates=rates,
            fetched_at=datetime.now(timezone.utc),
            source=PROVIDER_NAME,
        )

        with self._lock:
            self._cache[base_currency] = cache

        logger.info(
            "Fetched %d exchange rates for base %s from Frankfurter.",
            len(rates), base_currency,
        )

    def _http_get(self, url: str) -> dict:
        """Make an HTTP GET request and return parsed JSON."""
        try:
            request = urllib.request.Request(
                url,
                headers={"Accept": "application/json", "User-Agent": "ZenithX-ERP/1.0"},
            )
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                if response.status != 200:
                    raise CurrencyRateError(
                        f"API returned HTTP {response.status}"
                    )
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            raise CurrencyRateError(
                f"API HTTP error {e.code}: {e.reason}"
            ) from e
        except urllib.error.URLError as e:
            raise CurrencyRateError(
                f"Unable to reach exchange rate service: {e.reason}"
            ) from e
        except TimeoutError:
            raise CurrencyRateError(
                "Exchange rate request timed out. Please try again."
            )
        except OSError as e:
            raise CurrencyRateError(
                f"Network error: {e}"
            ) from e

        try:
            return json.loads(body)
        except json.JSONDecodeError as e:
            raise CurrencyRateError(
                f"Invalid JSON response from API: {e}"
            ) from e

    @staticmethod
    def _fallback_currency_list() -> List[CurrencyInfo]:
        """Minimal fallback list when API is unreachable."""
        fallback = [
            ("INR", "Indian Rupee"), ("USD", "US Dollar"), ("EUR", "Euro"),
            ("GBP", "British Pound"), ("JPY", "Japanese Yen"),
            ("CNY", "Chinese Yuan"), ("AUD", "Australian Dollar"),
            ("CAD", "Canadian Dollar"), ("CHF", "Swiss Franc"),
            ("SGD", "Singapore Dollar"), ("AED", "UAE Dirham"),
            ("SAR", "Saudi Riyal"),
        ]
        return [
            CurrencyInfo(code=c, name=n, symbol=_CURRENCY_SYMBOLS.get(c, ""))
            for c, n in fallback
        ]
