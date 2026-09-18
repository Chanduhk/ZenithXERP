export interface CommunicationLog {
  id: string;
  entity_type: string;
  entity_id: string;
  channel: string;
  recipient: string;
  status: string;
  subject?: string;
  error_message?: string;
  sent_at: string;
}

export interface ShareDocumentPayload {
  entity_type: string;
  entity_id: string;
  channel: string;
  recipient: string;
  subject?: string;
  body: string;
  pdf_base64: string;
}
