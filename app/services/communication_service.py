"""
ZenithX ERP — Communication Service

Orchestrates sending documents via the selected provider.
Logs attempts in CommunicationLog, and triggers notifications.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.models.communication_log import CommunicationLog
from app.repositories.communication_log_repository import CommunicationLogRepository
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.quotation_repository import QuotationRepository
from app.services.integration_service import IntegrationService
from app.services.pdf_service import PDFService
from app.services.notification_service import NotificationService

logger = logging.getLogger("app.services.communication")


class CommunicationService:
    """Provider-agnostic communication orchestrator."""

    def __init__(
        self,
        integration_service: IntegrationService,
        comm_repo: CommunicationLogRepository,
        invoice_repo: InvoiceRepository,
        quotation_repo: QuotationRepository,
        pdf_service: PDFService,
        notification_service: NotificationService,
    ) -> None:
        self._integration_service = integration_service
        self._comm_repo = comm_repo
        self._invoice_repo = invoice_repo
        self._quotation_repo = quotation_repo
        self._pdf_service = pdf_service
        self._notification_service = notification_service

    def send_document(
        self,
        company_id: str,
        user_id: str,
        provider_key: str,
        document_type: str,
        document_id: str,
        recipient: str,
        subject: str,
        message: str,
    ) -> dict:
        """Send a document via the specified provider."""
        # 1. Verify provider
        provider = self._integration_service.get_provider(provider_key)
        if not provider:
            return {"success": False, "error": f"Unknown provider: {provider_key}"}

        config = self._integration_service.get_decrypted_config(company_id, provider_key)
        if not config:
            return {
                "success": False,
                "error": f"{provider_key.capitalize()} is not configured or connected.",
            }

        # 2. Resolve document and get name
        doc_number = "document"
        if document_type == "invoice":
            doc = self._invoice_repo.get_by_id(document_id)
            if not doc or doc.company_id != company_id:
                return {"success": False, "error": "Invoice not found"}
            doc_number = doc.invoice_number
        elif document_type == "quotation":
            doc = self._quotation_repo.get_by_id(document_id)
            if not doc or doc.company_id != company_id:
                return {"success": False, "error": "Quotation not found"}
            doc_number = doc.quotation_number
        else:
            return {"success": False, "error": "Unsupported document type"}

        attachment_name = f"{doc_number}.pdf".replace("/", "_")

        # 3. Generate PDF via authoritative ReportLab PDFService
        try:
            from app.models.company import Company
            from app.models.customer import Customer
            session = self._invoice_repo._session
            company = session.query(Company).filter_by(id=company_id).first()
            customer = None
            if hasattr(doc, "customer_id") and doc.customer_id:
                customer = session.query(Customer).filter_by(id=doc.customer_id).first()

            if hasattr(self._pdf_service, "generate_invoice_pdf_bytes"):
                if document_type == "invoice":
                    pdf_bytes = self._pdf_service.generate_invoice_pdf_bytes(company, customer, doc)
                else:
                    pdf_bytes = self._pdf_service.generate_quotation_pdf_bytes(company, customer, doc)
            else:
                # Fallback to local PDFService instance if pdf_service mock or legacy
                from app.services.pdf_service import PDFService
                local_pdf_svc = PDFService()
                if document_type == "invoice":
                    pdf_bytes = local_pdf_svc.generate_invoice_pdf_bytes(company, customer, doc)
                else:
                    pdf_bytes = local_pdf_svc.generate_quotation_pdf_bytes(company, customer, doc)
            
            if not pdf_bytes:
                raise ValueError("Generated PDF is empty")
        except Exception as e:
            logger.error("Failed to generate PDF for %s %s: %s", document_type, document_id, e)
            return {"success": False, "error": "Failed to generate PDF document."}

        # 4. Send via provider
        result = provider.send_document(
            recipient=recipient,
            subject=subject,
            body=message,
            attachment_bytes=pdf_bytes,
            attachment_name=attachment_name,
            config=config,
        )

        # 5. Log communication
        log = CommunicationLog(
            company_id=company_id,
            user_id=user_id,
            provider=provider_key,
            direction="outbound",
            document_type=document_type,
            document_id=document_id,
            recipient=recipient,
            subject=subject,
            status=result.status,
            provider_ref_id=result.provider_ref_id,
            failure_reason=result.failure_reason,
            file_name=attachment_name,
            file_size_bytes=len(pdf_bytes),
        )
        self._comm_repo.create(log)

        # 6. Emit notification
        action = "WhatsApp message" if provider_key == "whatsapp" else "Email"
        if result.success:
            self._notification_service.emit_event(
                company_id=company_id,
                user_id=user_id,
                event_type=f"{'whatsapp' if provider_key == 'whatsapp' else 'email'}_sent",
                title=f"{action} sent",
                message=f"Successfully sent {doc_number} to {recipient}.",
                severity="success",
                entity_type=document_type,
                entity_id=document_id,
            )
        else:
            self._notification_service.emit_event(
                company_id=company_id,
                user_id=user_id,
                event_type=f"{'whatsapp' if provider_key == 'whatsapp' else 'email'}_failed",
                title=f"{action} failed",
                message=f"Failed to send {doc_number} to {recipient}. {result.failure_reason or ''}",
                severity="error",
                entity_type=document_type,
                entity_id=document_id,
            )

        if not result.success:
            return {"success": False, "error": result.failure_reason or "Send failed"}
            
        return {"success": True, "status": result.status}

    def get_history(self, document_type: str, document_id: str) -> list[CommunicationLog]:
        """Get communication history for a document."""
        return self._comm_repo.get_by_document(document_type, document_id)
