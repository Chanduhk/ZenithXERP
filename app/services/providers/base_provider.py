"""
ZenithX ERP — Base Communication Provider

Abstract interface that all providers (Gmail, Outlook, SMTP, WhatsApp)
must implement. Ensures a uniform API for the CommunicationService.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger("app.providers")


@dataclass
class SendResult:
    """Result of a send attempt."""

    success: bool
    provider_ref_id: Optional[str] = None
    status: str = "sent"  # sent, pending, failed
    failure_reason: Optional[str] = None


class BaseProvider(ABC):
    """Abstract base for all communication providers.

    Each concrete provider must implement at minimum:
      - send_document() — send a PDF attachment
      - test_connection() — verify configuration is valid
    """

    provider_key: str = ""

    @abstractmethod
    def send_document(
        self,
        *,
        recipient: str,
        subject: str,
        body: str,
        attachment_bytes: bytes,
        attachment_name: str,
        config: dict,
        cc: Optional[list[str]] = None,
        bcc: Optional[list[str]] = None,
    ) -> SendResult:
        """Send a document (PDF) to a recipient.

        Args:
            recipient: Email address or phone number.
            subject: Email subject (may be unused for WhatsApp).
            body: Message body text.
            attachment_bytes: Raw PDF bytes.
            attachment_name: Filename for the attachment.
            config: Decrypted provider configuration dict.
            cc: Optional CC recipients (email only).
            bcc: Optional BCC recipients (email only).

        Returns:
            SendResult with success status and optional reference ID.
        """
        ...

    @abstractmethod
    def test_connection(self, config: dict) -> SendResult:
        """Test whether the provider configuration is valid.

        Returns:
            SendResult with success=True if valid, else failure_reason.
        """
        ...

    def get_auth_url(self, state: str, redirect_uri: str) -> Optional[str]:
        """Return the OAuth authorization URL for this provider.

        Only relevant for OAuth-based providers (Gmail, Outlook).
        Returns None for non-OAuth providers.
        """
        return None

    def handle_callback(self, code: str, redirect_uri: str) -> Optional[dict]:
        """Process an OAuth callback and return token data.

        Only relevant for OAuth-based providers.
        Returns None for non-OAuth providers.
        """
        return None
