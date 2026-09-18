"""
ZenithX ERP — Microsoft Outlook / Microsoft 365 Communication Provider

Handles OAuth2-based authentication and sending via the Microsoft Graph API.
Requires Azure AD app registration configured in .env.
"""

from __future__ import annotations

import base64
import json
import logging
from typing import Optional
from urllib.parse import urlencode

import requests

from app.services.providers.base_provider import BaseProvider, SendResult

logger = logging.getLogger("app.providers.outlook")

# Microsoft OAuth / Graph endpoints
MS_AUTH_URL = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
MS_TOKEN_URL = "https://login.microsoftonline.com/common/oauth2/v2.0/token"
GRAPH_SEND_URL = "https://graph.microsoft.com/v1.0/me/sendMail"
GRAPH_ME_URL = "https://graph.microsoft.com/v1.0/me"

MS_SCOPES = [
    "openid",
    "profile",
    "email",
    "Mail.Send",
    "User.Read",
    "offline_access",
]


class OutlookProvider(BaseProvider):
    """Microsoft Outlook provider using OAuth2 and Microsoft Graph API."""

    provider_key = "outlook"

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
        """Send email with PDF attachment via Microsoft Graph API."""
        access_token = config.get("access_token")
        if not access_token:
            return SendResult(
                success=False,
                status="failed",
                failure_reason="Outlook access token is missing. Please reconnect Outlook.",
            )

        try:
            # Build Graph API mail payload
            to_recipients = [{"emailAddress": {"address": recipient}}]
            cc_recipients = (
                [{"emailAddress": {"address": addr}} for addr in cc] if cc else []
            )
            bcc_recipients = (
                [{"emailAddress": {"address": addr}} for addr in bcc] if bcc else []
            )

            attachment_b64 = base64.b64encode(attachment_bytes).decode("utf-8")

            mail_payload = {
                "message": {
                    "subject": subject,
                    "body": {"contentType": "Text", "content": body},
                    "toRecipients": to_recipients,
                    "ccRecipients": cc_recipients,
                    "bccRecipients": bcc_recipients,
                    "attachments": [
                        {
                            "@odata.type": "#microsoft.graph.fileAttachment",
                            "name": attachment_name,
                            "contentType": "application/pdf",
                            "contentBytes": attachment_b64,
                        }
                    ],
                }
            }

            response = requests.post(
                GRAPH_SEND_URL,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                json=mail_payload,
                timeout=30,
            )

            if response.status_code == 202:
                logger.info("Outlook email sent to %s", recipient)
                return SendResult(success=True, status="sent")
            elif response.status_code == 401:
                return SendResult(
                    success=False,
                    status="failed",
                    failure_reason="Outlook authorization has expired. Please reconnect Outlook from Settings → Integrations.",
                )
            else:
                error_detail = response.text[:200]
                logger.error("Graph API error %d: %s", response.status_code, error_detail)
                return SendResult(
                    success=False,
                    status="failed",
                    failure_reason=f"Outlook API error ({response.status_code}). Please try again.",
                )

        except requests.exceptions.ConnectionError:
            return SendResult(
                success=False,
                status="failed",
                failure_reason="Unable to connect to Outlook. Please check your internet connection.",
            )
        except Exception as e:
            logger.error("Outlook send failed: %s", e)
            return SendResult(
                success=False,
                status="failed",
                failure_reason=f"Failed to send via Outlook: {str(e)}",
            )

    def test_connection(self, config: dict) -> SendResult:
        """Test Outlook connection by fetching user profile."""
        access_token = config.get("access_token")
        if not access_token:
            return SendResult(
                success=False, status="failed",
                failure_reason="Outlook access token is missing.",
            )

        try:
            response = requests.get(
                GRAPH_ME_URL,
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=15,
            )
            if response.status_code == 200:
                return SendResult(success=True, status="sent")
            elif response.status_code == 401:
                return SendResult(
                    success=False, status="failed",
                    failure_reason="Outlook authorization has expired. Please reconnect.",
                )
            else:
                return SendResult(
                    success=False, status="failed",
                    failure_reason=f"Outlook API returned status {response.status_code}.",
                )
        except Exception as e:
            return SendResult(
                success=False, status="failed",
                failure_reason=f"Outlook connection test failed: {str(e)}",
            )

    def get_auth_url(self, state: str, redirect_uri: str) -> Optional[str]:
        """Build the Microsoft OAuth2 authorization URL."""
        from app.config.app_config import AppConfig

        app_config = AppConfig.get_instance()
        client_id = getattr(app_config.settings, "MICROSOFT_CLIENT_ID", None)
        if not client_id:
            return None

        params = {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(MS_SCOPES),
            "response_mode": "query",
            "state": state,
        }
        return f"{MS_AUTH_URL}?{urlencode(params)}"

    def handle_callback(self, code: str, redirect_uri: str) -> Optional[dict]:
        """Exchange authorization code for tokens."""
        from app.config.app_config import AppConfig

        app_config = AppConfig.get_instance()
        client_id = getattr(app_config.settings, "MICROSOFT_CLIENT_ID", None)
        client_secret = getattr(app_config.settings, "MICROSOFT_CLIENT_SECRET", None)

        if not client_id or not client_secret:
            return None

        try:
            response = requests.post(
                MS_TOKEN_URL,
                data={
                    "code": code,
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "redirect_uri": redirect_uri,
                    "grant_type": "authorization_code",
                    "scope": " ".join(MS_SCOPES),
                },
                timeout=30,
            )
            if response.status_code == 200:
                token_data = response.json()

                # Fetch user's email via Graph /me
                profile_resp = requests.get(
                    GRAPH_ME_URL,
                    headers={"Authorization": f"Bearer {token_data['access_token']}"},
                    timeout=15,
                )
                email = ""
                if profile_resp.status_code == 200:
                    profile = profile_resp.json()
                    email = profile.get("mail") or profile.get("userPrincipalName", "")

                return {
                    "access_token": token_data.get("access_token"),
                    "refresh_token": token_data.get("refresh_token"),
                    "token_type": token_data.get("token_type"),
                    "expires_in": token_data.get("expires_in"),
                    "email": email,
                }
            else:
                logger.error("Outlook token exchange failed: %s", response.text[:200])
                return None

        except Exception as e:
            logger.error("Outlook OAuth callback failed: %s", e)
            return None
