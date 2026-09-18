"""
ZenithX ERP — Gmail Communication Provider

Handles OAuth2-based authentication and sending via the Gmail API.
Requires Google Cloud Console OAuth credentials configured in .env.
"""

from __future__ import annotations

import base64
import json
import logging
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional
from urllib.parse import urlencode

import requests

from app.services.providers.base_provider import BaseProvider, SendResult

logger = logging.getLogger("app.providers.gmail")

# Google OAuth endpoints
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GMAIL_SEND_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"
GMAIL_PROFILE_URL = "https://gmail.googleapis.com/gmail/v1/users/me/profile"

GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.readonly",
]


class GmailProvider(BaseProvider):
    """Gmail provider using Google OAuth2 and Gmail API."""

    provider_key = "gmail"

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
        """Send email with PDF attachment via Gmail API."""
        access_token = config.get("access_token")
        if not access_token:
            return SendResult(
                success=False,
                status="failed",
                failure_reason="Gmail access token is missing. Please reconnect Gmail.",
            )

        try:
            from_email = config.get("email", "me")

            # Build MIME message
            msg = MIMEMultipart()
            msg["From"] = from_email
            msg["To"] = recipient
            msg["Subject"] = subject

            if cc:
                msg["Cc"] = ", ".join(cc)

            msg.attach(MIMEText(body, "plain", "utf-8"))

            pdf_part = MIMEApplication(attachment_bytes, _subtype="pdf")
            pdf_part.add_header(
                "Content-Disposition", "attachment", filename=attachment_name
            )
            msg.attach(pdf_part)

            # Encode for Gmail API
            raw_message = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")

            response = requests.post(
                GMAIL_SEND_URL,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                json={"raw": raw_message},
                timeout=30,
            )

            if response.status_code == 200:
                data = response.json()
                logger.info("Gmail email sent to %s, message_id=%s", recipient, data.get("id"))
                return SendResult(
                    success=True,
                    status="sent",
                    provider_ref_id=data.get("id"),
                )
            elif response.status_code == 401:
                return SendResult(
                    success=False,
                    status="failed",
                    failure_reason="Gmail authorization has expired. Please reconnect Gmail from Settings → Integrations.",
                )
            else:
                error_detail = response.text[:200]
                logger.error("Gmail API error %d: %s", response.status_code, error_detail)
                return SendResult(
                    success=False,
                    status="failed",
                    failure_reason=f"Gmail API error ({response.status_code}). Please try again.",
                )

        except requests.exceptions.ConnectionError:
            return SendResult(
                success=False,
                status="failed",
                failure_reason="Unable to connect to Gmail. Please check your internet connection.",
            )
        except Exception as e:
            logger.error("Gmail send failed: %s", e)
            return SendResult(
                success=False,
                status="failed",
                failure_reason=f"Failed to send via Gmail: {str(e)}",
            )

    def test_connection(self, config: dict) -> SendResult:
        """Test Gmail connection by fetching user profile."""
        access_token = config.get("access_token")
        if not access_token:
            return SendResult(
                success=False,
                status="failed",
                failure_reason="Gmail access token is missing.",
            )

        try:
            response = requests.get(
                GMAIL_PROFILE_URL,
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=15,
            )
            if response.status_code == 200:
                return SendResult(success=True, status="sent")
            elif response.status_code == 401:
                return SendResult(
                    success=False,
                    status="failed",
                    failure_reason="Gmail authorization has expired. Please reconnect.",
                )
            else:
                return SendResult(
                    success=False,
                    status="failed",
                    failure_reason=f"Gmail API returned status {response.status_code}.",
                )
        except Exception as e:
            return SendResult(
                success=False,
                status="failed",
                failure_reason=f"Gmail connection test failed: {str(e)}",
            )

    def get_auth_url(self, state: str, redirect_uri: str) -> Optional[str]:
        """Build the Google OAuth2 authorization URL."""
        from app.config.app_config import AppConfig

        app_config = AppConfig.get_instance()
        client_id = getattr(app_config.settings, "GOOGLE_CLIENT_ID", None)
        if not client_id:
            return None

        params = {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(GMAIL_SCOPES),
            "access_type": "offline",
            "prompt": "consent",
            "state": state,
        }
        return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"

    def handle_callback(self, code: str, redirect_uri: str) -> Optional[dict]:
        """Exchange authorization code for tokens."""
        from app.config.app_config import AppConfig

        app_config = AppConfig.get_instance()
        client_id = getattr(app_config.settings, "GOOGLE_CLIENT_ID", None)
        client_secret = getattr(app_config.settings, "GOOGLE_CLIENT_SECRET", None)

        if not client_id or not client_secret:
            return None

        try:
            response = requests.post(
                GOOGLE_TOKEN_URL,
                data={
                    "code": code,
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "redirect_uri": redirect_uri,
                    "grant_type": "authorization_code",
                },
                timeout=30,
            )
            if response.status_code == 200:
                token_data = response.json()

                # Fetch user's email
                profile_resp = requests.get(
                    GMAIL_PROFILE_URL,
                    headers={"Authorization": f"Bearer {token_data['access_token']}"},
                    timeout=15,
                )
                email = ""
                if profile_resp.status_code == 200:
                    email = profile_resp.json().get("emailAddress", "")

                return {
                    "access_token": token_data.get("access_token"),
                    "refresh_token": token_data.get("refresh_token"),
                    "token_type": token_data.get("token_type"),
                    "expires_in": token_data.get("expires_in"),
                    "email": email,
                }
            else:
                logger.error("Gmail token exchange failed: %s", response.text[:200])
                return None

        except Exception as e:
            logger.error("Gmail OAuth callback failed: %s", e)
            return None
