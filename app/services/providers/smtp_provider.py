"""
ZenithX ERP — SMTP Communication Provider

Handles sending emails via standard SMTP (for MilesWeb / Business Email).
"""

from __future__ import annotations

import logging
import smtplib
import ssl
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

from app.services.providers.base_provider import BaseProvider, SendResult

logger = logging.getLogger("app.providers.smtp")


class SmtpProvider(BaseProvider):
    """SMTP email provider for business email / MilesWeb."""

    provider_key = "smtp"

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
        """Send an email with PDF attachment via SMTP."""
        try:
            host = config.get("smtp_host", "")
            port = int(config.get("smtp_port", 587))
            username = config.get("smtp_username", "")
            password = config.get("smtp_password", "")
            from_email = config.get("from_email", username)
            from_name = config.get("from_name", "")
            use_tls = config.get("use_tls", True)

            if not host or not username or not password:
                return SendResult(
                    success=False,
                    status="failed",
                    failure_reason="SMTP configuration is incomplete. "
                    "Please configure host, username, and password.",
                )

            # Build the email
            msg = MIMEMultipart()
            msg["From"] = f"{from_name} <{from_email}>" if from_name else from_email
            msg["To"] = recipient
            msg["Subject"] = subject

            if cc:
                msg["Cc"] = ", ".join(cc)

            msg.attach(MIMEText(body, "plain", "utf-8"))

            # Attach PDF
            pdf_part = MIMEApplication(attachment_bytes, _subtype="pdf")
            pdf_part.add_header(
                "Content-Disposition", "attachment", filename=attachment_name
            )
            msg.attach(pdf_part)

            # Build recipient list
            all_recipients = [recipient]
            if cc:
                all_recipients.extend(cc)
            if bcc:
                all_recipients.extend(bcc)

            # Send
            if use_tls and port == 465:
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(host, port, context=context, timeout=30) as server:
                    server.login(username, password)
                    server.sendmail(from_email, all_recipients, msg.as_string())
            else:
                with smtplib.SMTP(host, port, timeout=30) as server:
                    if use_tls:
                        context = ssl.create_default_context()
                        server.starttls(context=context)
                    server.login(username, password)
                    server.sendmail(from_email, all_recipients, msg.as_string())

            logger.info("SMTP email sent to %s via %s", recipient, host)
            return SendResult(success=True, status="sent")

        except smtplib.SMTPAuthenticationError as e:
            logger.error("SMTP authentication failed: %s", e)
            return SendResult(
                success=False,
                status="failed",
                failure_reason="SMTP authentication failed. Please check credentials.",
            )
        except smtplib.SMTPConnectError as e:
            logger.error("SMTP connection failed: %s", e)
            return SendResult(
                success=False,
                status="failed",
                failure_reason=f"Could not connect to SMTP server {config.get('smtp_host', '')}.",
            )
        except Exception as e:
            logger.error("SMTP send failed: %s", e)
            return SendResult(
                success=False,
                status="failed",
                failure_reason=f"Failed to send email: {str(e)}",
            )

    def test_connection(self, config: dict) -> SendResult:
        """Test SMTP connection by authenticating without sending."""
        try:
            host = config.get("smtp_host", "")
            port = int(config.get("smtp_port", 587))
            username = config.get("smtp_username", "")
            password = config.get("smtp_password", "")
            use_tls = config.get("use_tls", True)

            if not host or not username or not password:
                return SendResult(
                    success=False,
                    status="failed",
                    failure_reason="SMTP configuration is incomplete.",
                )

            if use_tls and port == 465:
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(host, port, context=context, timeout=15) as server:
                    server.login(username, password)
            else:
                with smtplib.SMTP(host, port, timeout=15) as server:
                    server.ehlo()
                    if use_tls:
                        context = ssl.create_default_context()
                        server.starttls(context=context)
                    server.login(username, password)

            return SendResult(success=True, status="sent")

        except smtplib.SMTPAuthenticationError:
            return SendResult(
                success=False,
                status="failed",
                failure_reason="SMTP authentication failed. Check username/password.",
            )
        except Exception as e:
            return SendResult(
                success=False,
                status="failed",
                failure_reason=f"Connection test failed: {str(e)}",
            )
