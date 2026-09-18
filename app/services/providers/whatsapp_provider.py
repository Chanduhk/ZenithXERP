"""
ZenithX ERP — WhatsApp Business Cloud API Provider

Uses the official WhatsApp Business Cloud API (Meta) to send
documents and messages. Requires a registered WhatsApp Business
account and API credentials.
"""

from __future__ import annotations

import json
import logging
from typing import Optional

import requests

from app.services.providers.base_provider import BaseProvider, SendResult

logger = logging.getLogger("app.providers.whatsapp")

# WhatsApp Cloud API endpoints (Meta)
WA_API_BASE = "https://graph.facebook.com/v18.0"


class WhatsAppProvider(BaseProvider):
    """WhatsApp Business Cloud API provider."""

    provider_key = "whatsapp"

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
        """Send a document via WhatsApp Business Cloud API.

        Flow:
        1. Upload the PDF as media to the WhatsApp Cloud API.
        2. Send a document message referencing the uploaded media.
        """
        access_token = config.get("access_token")
        phone_number_id = config.get("phone_number_id")

        if not access_token or not phone_number_id:
            return SendResult(
                success=False,
                status="failed",
                failure_reason="WhatsApp configuration is incomplete. "
                "Please configure access token and phone number ID.",
            )

        # Normalize phone number (remove spaces, dashes)
        clean_phone = recipient.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
        if not clean_phone.startswith("+"):
            # Assume Indian number if no country code
            if len(clean_phone) == 10:
                clean_phone = f"91{clean_phone}"

        try:
            # Step 1: Upload the PDF
            upload_url = f"{WA_API_BASE}/{phone_number_id}/media"
            upload_resp = requests.post(
                upload_url,
                headers={"Authorization": f"Bearer {access_token}"},
                files={
                    "file": (attachment_name, attachment_bytes, "application/pdf"),
                },
                data={
                    "messaging_product": "whatsapp",
                    "type": "application/pdf",
                },
                timeout=30,
            )

            if upload_resp.status_code != 200:
                logger.error("WhatsApp media upload failed: %s", upload_resp.text[:200])
                return SendResult(
                    success=False,
                    status="failed",
                    failure_reason="Failed to upload document to WhatsApp.",
                )

            media_id = upload_resp.json().get("id")
            if not media_id:
                return SendResult(
                    success=False,
                    status="failed",
                    failure_reason="WhatsApp media upload returned no media ID.",
                )

            # Step 2: Send document message
            send_url = f"{WA_API_BASE}/{phone_number_id}/messages"
            message_payload = {
                "messaging_product": "whatsapp",
                "to": clean_phone,
                "type": "document",
                "document": {
                    "id": media_id,
                    "filename": attachment_name,
                    "caption": body[:1024] if body else "",
                },
            }

            send_resp = requests.post(
                send_url,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                json=message_payload,
                timeout=30,
            )

            if send_resp.status_code in (200, 201):
                data = send_resp.json()
                messages = data.get("messages", [{}])
                msg_id = messages[0].get("id", "") if messages else ""
                logger.info("WhatsApp document sent to %s, msg_id=%s", clean_phone, msg_id)
                return SendResult(
                    success=True,
                    status="sent",
                    provider_ref_id=msg_id,
                )
            elif send_resp.status_code == 401:
                return SendResult(
                    success=False,
                    status="failed",
                    failure_reason="WhatsApp access token has expired. Please reconnect.",
                )
            else:
                error_detail = send_resp.text[:200]
                logger.error("WhatsApp send error %d: %s", send_resp.status_code, error_detail)
                return SendResult(
                    success=False,
                    status="failed",
                    failure_reason=f"WhatsApp API error ({send_resp.status_code}).",
                )

        except requests.exceptions.ConnectionError:
            return SendResult(
                success=False,
                status="failed",
                failure_reason="Unable to connect to WhatsApp. Please check your internet connection.",
            )
        except Exception as e:
            logger.error("WhatsApp send failed: %s", e)
            return SendResult(
                success=False,
                status="failed",
                failure_reason=f"Failed to send via WhatsApp: {str(e)}",
            )

    def test_connection(self, config: dict) -> SendResult:
        """Test WhatsApp connection by checking the phone number status."""
        access_token = config.get("access_token")
        phone_number_id = config.get("phone_number_id")

        if not access_token or not phone_number_id:
            return SendResult(
                success=False,
                status="failed",
                failure_reason="WhatsApp configuration is incomplete.",
            )

        try:
            url = f"{WA_API_BASE}/{phone_number_id}"
            response = requests.get(
                url,
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=15,
            )
            if response.status_code == 200:
                return SendResult(success=True, status="sent")
            elif response.status_code == 401:
                return SendResult(
                    success=False,
                    status="failed",
                    failure_reason="WhatsApp access token has expired.",
                )
            else:
                return SendResult(
                    success=False,
                    status="failed",
                    failure_reason=f"WhatsApp API returned status {response.status_code}.",
                )
        except Exception as e:
            return SendResult(
                success=False,
                status="failed",
                failure_reason=f"WhatsApp connection test failed: {str(e)}",
            )
