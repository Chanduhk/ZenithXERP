"""
ZenithX ERP — Integration Service

Central service for managing provider connections. Handles
connect/disconnect, test connection, OAuth flows, and encrypted
credential storage.
"""

from __future__ import annotations

import json
import logging
import secrets
import time
from datetime import datetime, timezone
from typing import Optional

from cryptography.fernet import Fernet

from app.config.app_config import AppConfig
from app.models.integration_connection import IntegrationConnection
from app.repositories.integration_repository import IntegrationRepository
from app.services.providers.base_provider import BaseProvider
from app.services.providers.gmail_provider import GmailProvider
from app.services.providers.outlook_provider import OutlookProvider
from app.services.providers.smtp_provider import SmtpProvider
from app.services.providers.whatsapp_provider import WhatsAppProvider

logger = logging.getLogger("app.services.integration")

# Provider metadata for UI display
PROVIDER_META = {
    "gmail": {
        "name": "Gmail",
        "description": "Send invoices and quotations through your Gmail account.",
        "auth_type": "oauth",
        "icon": "mail",
    },
    "outlook": {
        "name": "Outlook",
        "description": "Send invoices and quotations through Microsoft Outlook / 365.",
        "auth_type": "oauth",
        "icon": "mail",
    },
    "smtp": {
        "name": "Business Email",
        "description": "Send through your business email using SMTP (MilesWeb, etc.).",
        "auth_type": "credentials",
        "icon": "at-sign",
    },
    "whatsapp": {
        "name": "WhatsApp",
        "description": "Share documents via WhatsApp Business.",
        "auth_type": "credentials",
        "icon": "message-circle",
    },
}


class IntegrationService:
    """Manages provider connections and credential security."""

    def __init__(self, repo: IntegrationRepository) -> None:
        self._repo = repo
        self._providers: dict[str, BaseProvider] = {
            "gmail": GmailProvider(),
            "outlook": OutlookProvider(),
            "smtp": SmtpProvider(),
            "whatsapp": WhatsAppProvider(),
        }
        self._fernet = self._init_fernet()

        # OAuth state tracking (in-memory, short-lived)
        self._oauth_states: dict[str, dict] = {}

    def _init_fernet(self) -> Optional[Fernet]:
        """Initialize Fernet encryption from environment key."""
        try:
            config = AppConfig.get_instance()
            key = getattr(config.settings, "ENCRYPTION_KEY", None)
            if key:
                return Fernet(key.encode() if isinstance(key, str) else key)
            # Auto-generate a key if none exists (first run)
            new_key = Fernet.generate_key()
            logger.warning(
                "No ENCRYPTION_KEY found in environment. Generated a temporary key. "
                "Set ENCRYPTION_KEY in .env for production."
            )
            return Fernet(new_key)
        except Exception as e:
            logger.error("Failed to initialize encryption: %s", e)
            return None

    # ── List / Status ───────────────────────────────────────────────────

    def list_integrations(self, company_id: str) -> list[dict]:
        """Return all provider statuses for a company."""
        connections = self._repo.get_by_company(company_id)
        conn_map = {c.provider: c for c in connections}

        result = []
        for key, meta in PROVIDER_META.items():
            conn = conn_map.get(key)
            item = {
                "provider": key,
                "name": meta["name"],
                "description": meta["description"],
                "auth_type": meta["auth_type"],
                "icon": meta["icon"],
                "status": conn.status if conn else "disconnected",
                "account_identifier": conn.account_identifier if conn else None,
                "last_verified_at": (
                    conn.last_verified_at.isoformat() if conn and conn.last_verified_at else None
                ),
            }
            result.append(item)
        return result

    def get_provider_status(self, company_id: str, provider: str) -> dict:
        """Get status of a specific provider."""
        conn = self._repo.get_by_provider(company_id, provider)
        meta = PROVIDER_META.get(provider, {})
        return {
            "provider": provider,
            "name": meta.get("name", provider),
            "status": conn.status if conn else "disconnected",
            "account_identifier": conn.account_identifier if conn else None,
        }

    # ── Connect / Disconnect ────────────────────────────────────────────

    def connect_provider(
        self,
        company_id: str,
        user_id: str,
        provider: str,
        config_data: dict,
    ) -> dict:
        """Connect/configure a provider with credentials."""
        if provider not in self._providers:
            return {"success": False, "error": f"Unknown provider: {provider}"}

        conn = self._repo.get_by_provider(company_id, provider)
        encrypted = self._encrypt_config(config_data)

        account_id = config_data.get(
            "email",
            config_data.get("from_email", config_data.get("phone_number", "")),
        )

        if conn:
            conn.encrypted_config = encrypted  # type: ignore[assignment]
            conn.status = "connected"  # type: ignore[assignment]
            conn.account_identifier = account_id  # type: ignore[assignment]
            conn.user_id = user_id  # type: ignore[assignment]
            conn.last_verified_at = datetime.now(timezone.utc)  # type: ignore[assignment]
            self._repo.update(conn)
        else:
            conn = IntegrationConnection(
                company_id=company_id,
                user_id=user_id,
                provider=provider,
                status="connected",
                account_identifier=account_id,
                encrypted_config=encrypted,
                last_verified_at=datetime.now(timezone.utc),
            )
            self._repo.create(conn)

        return {"success": True, "status": "connected", "account_identifier": account_id}

    def disconnect_provider(self, company_id: str, provider: str) -> dict:
        """Disconnect a provider."""
        conn = self._repo.get_by_provider(company_id, provider)
        if not conn:
            return {"success": False, "error": "Provider not found"}

        conn.status = "disconnected"  # type: ignore[assignment]
        conn.encrypted_config = None  # type: ignore[assignment]
        conn.account_identifier = None  # type: ignore[assignment]
        self._repo.update(conn)
        return {"success": True, "status": "disconnected"}

    def test_connection(self, company_id: str, provider: str) -> dict:
        """Test a provider's connection."""
        conn = self._repo.get_by_provider(company_id, provider)
        if not conn or not conn.encrypted_config:
            return {"success": False, "error": "Provider not configured"}

        provider_impl = self._providers.get(provider)
        if not provider_impl:
            return {"success": False, "error": "Unknown provider"}

        config = self._decrypt_config(conn.encrypted_config)
        result = provider_impl.test_connection(config)

        # Update status based on result
        if result.success:
            conn.status = "connected"  # type: ignore[assignment]
            conn.last_verified_at = datetime.now(timezone.utc)  # type: ignore[assignment]
        else:
            conn.status = "error"  # type: ignore[assignment]
        self._repo.update(conn)

        return {
            "success": result.success,
            "status": conn.status,
            "error": result.failure_reason,
        }

    # ── OAuth Flows ─────────────────────────────────────────────────────

    def get_oauth_auth_url(
        self, company_id: str, user_id: str, provider: str, redirect_uri: str
    ) -> Optional[str]:
        """Generate an OAuth authorization URL with secure state."""
        provider_impl = self._providers.get(provider)
        if not provider_impl:
            return None

        state = secrets.token_urlsafe(32)
        self._oauth_states[state] = {
            "company_id": company_id,
            "user_id": user_id,
            "provider": provider,
            "created_at": time.time(),
        }
        # Cleanup old states
        self._cleanup_oauth_states()

        return provider_impl.get_auth_url(state, redirect_uri)

    def handle_oauth_callback(
        self, provider: str, code: str, state: str, redirect_uri: str
    ) -> dict:
        """Process an OAuth callback."""
        # Validate state
        state_data = self._oauth_states.pop(state, None)
        if not state_data:
            return {"success": False, "error": "Invalid or expired OAuth state"}

        if state_data["provider"] != provider:
            return {"success": False, "error": "Provider mismatch in OAuth state"}

        provider_impl = self._providers.get(provider)
        if not provider_impl:
            return {"success": False, "error": "Unknown provider"}

        token_data = provider_impl.handle_callback(code, redirect_uri)
        if not token_data:
            return {"success": False, "error": "Failed to exchange authorization code"}

        # Store the connection
        return self.connect_provider(
            company_id=state_data["company_id"],
            user_id=state_data["user_id"],
            provider=provider,
            config_data=token_data,
        )

    def _cleanup_oauth_states(self) -> None:
        """Remove expired OAuth states (10 minute TTL)."""
        now = time.time()
        expired = [k for k, v in self._oauth_states.items() if now - v["created_at"] > 600]
        for k in expired:
            del self._oauth_states[k]

    # ── Provider Access ─────────────────────────────────────────────────

    def get_provider(self, provider: str) -> Optional[BaseProvider]:
        """Return the provider implementation."""
        return self._providers.get(provider)

    def get_decrypted_config(self, company_id: str, provider: str) -> Optional[dict]:
        """Return decrypted config for a provider (used by CommunicationService)."""
        conn = self._repo.get_by_provider(company_id, provider)
        if not conn or not conn.encrypted_config or conn.status != "connected":
            return None
        return self._decrypt_config(conn.encrypted_config)

    # ── Encryption ──────────────────────────────────────────────────────

    def _encrypt_config(self, config: dict) -> str:
        """Encrypt a config dict to a string."""
        plaintext = json.dumps(config).encode("utf-8")
        if self._fernet:
            return self._fernet.encrypt(plaintext).decode("utf-8")
        # Fallback: base64 (NOT production-safe, only if no key set)
        import base64
        return base64.b64encode(plaintext).decode("utf-8")

    def _decrypt_config(self, encrypted: str) -> dict:
        """Decrypt a config string back to a dict."""
        try:
            if self._fernet:
                plaintext = self._fernet.decrypt(encrypted.encode("utf-8"))
                return json.loads(plaintext)
            import base64
            plaintext = base64.b64decode(encrypted.encode("utf-8"))
            return json.loads(plaintext)
        except Exception as e:
            logger.error("Failed to decrypt config: %s", e)
            return {}
