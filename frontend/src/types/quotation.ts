export const DocumentType = {
  QUOTATION: 'quotation',
  ESTIMATE: 'estimate',
  PROFORMA_INVOICE: 'proforma_invoice',
  BOQ: 'boq',
} as const;
export type DocumentType = typeof DocumentType[keyof typeof DocumentType];

export const QuotationStatus = {
  DRAFT: 'draft',
  SENT: 'sent',
  ACCEPTED: 'accepted',
  REJECTED: 'rejected',
  EXPIRED: 'expired',
  CONVERTED_TO_INVOICE: 'converted_to_invoice',
} as const;
export type QuotationStatus = typeof QuotationStatus[keyof typeof QuotationStatus];

export const LineItemType = {
  PRODUCT: 'product',
  SERVICE: 'service',
  CUSTOM: 'custom',
} as const;
export type LineItemType = typeof LineItemType[keyof typeof LineItemType];

export interface QuotationLineItem {
  id: string;
  product_id: string | null;
  service_id: string | null;
  item_type: LineItemType;
  description: string;
  quantity: number;
  unit: string;
  unit_cost: number;
  markup_percentage: number;
  unit_price: number;
  tax_rate: number;
  total: number;
  sort_order: number;
}

export interface QuotationRoom {
  id: string;
  name: string;
  description: string | null;
  sort_order: number;
  line_items: QuotationLineItem[];
}

export interface CustomerBrief {
  id: string;
  name: string;
  customer_code: string | null;
}

export interface Quotation {
  id: string;
  document_number: string;
  document_type: DocumentType;
  status: QuotationStatus;
  document_date: string;
  valid_until: string | null;
  customer_id: string;
  project_id: string | null;
  
  subtotal: number;
  tax_total: number;
  discount: number;
  grand_total: number;
  
  terms_and_conditions: string | null;
  notes: string | null;
  
  customer?: CustomerBrief;
  rooms?: QuotationRoom[];
}

export interface QuotationItemCreate {
  product_id?: string | null;
  service_id?: string | null;
  description: string;
  quantity: number;
  unit?: string;
  unit_price?: number;
  unit_cost?: number;
  markup_percentage?: number;
  tax_rate?: number;
  hsn_code?: string | null;
}

export interface QuotationCreate {
  customer_id: string;
  document_number?: string | null;
  document_type?: DocumentType;
  document_date?: string | null;
  valid_until?: string | null;
  project_id?: string | null;
  terms_and_conditions?: string | null;
  notes?: string | null;
  items?: QuotationItemCreate[];
}

export interface QuotationUpdate {
  customer_id?: string | null;
  document_number?: string | null;
  document_type?: DocumentType | null;
  document_date?: string | null;
  valid_until?: string | null;
  status?: QuotationStatus | null;
  project_id?: string | null;
  terms_and_conditions?: string | null;
  notes?: string | null;
  items?: QuotationItemCreate[];
}

export interface QuotationListResponse {
  items: Quotation[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}
