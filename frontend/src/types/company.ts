export interface Company {
  id: string;
  name: string;
  legal_name?: string | null;
  business_type?: string | null;
  industry?: string | null;
  tagline?: string | null;
  invoice_terms_and_conditions?: string | null;
  quotation_terms_and_conditions?: string | null;
  thank_you_message?: string | null;
  address_line1?: string | null;
  address_line2?: string | null;
  city?: string | null;
  state?: string | null;
  country?: string | null;
  pincode?: string | null;
  phone?: string | null;
  email?: string | null;
  website?: string | null;
  gstin?: string | null;
  pan?: string | null;
  cin?: string | null;
  bank_name?: string | null;
  bank_branch?: string | null;
  account_number?: string | null;
  ifsc_code?: string | null;
  upi_id?: string | null;
  currency?: string | null;
  currency_symbol?: string | null;
  logo_path?: string | null;
  settings?: any;
  financial_year_start?: string | null;
  year_established?: string | null;
  brand_name?: string | null;
  authorized_signatory?: string | null;
  business_description?: string | null;
  alternate_phone?: string | null;
  alternate_email?: string | null;
  alternate_website?: string | null;
  invoice_prefix?: string | null;
  quotation_prefix?: string | null;
  invoice_number_format?: string | null;
  quotation_number_format?: string | null;
}

export interface NumberingPreviewItem {
  id: string;
  current_number: string;
  proposed_number?: string | null;
  document_date?: string | null;
  financial_year?: string | null;
  sequence?: number | null;
  status: string;
  is_draft: boolean;
  can_convert: boolean;
  reason?: string | null;
}

export interface NumberingPreviewResponse {
  document_type: 'invoice' | 'quotation';
  target_format: string;
  target_prefix: string;
  total_count: number;
  draft_count: number;
  issued_count: number;
  unconvertible_count: number;
  has_conflicts: boolean;
  conflict_messages: string[];
  items: NumberingPreviewItem[];
}

export interface NumberingPreviewRequest {
  document_type: 'invoice' | 'quotation';
  target_format: string;
  target_prefix?: string | null;
  scope?: 'all' | 'drafts_only';
}

export interface NumberingApplyRequest {
  document_type: 'invoice' | 'quotation';
  target_format: string;
  target_prefix?: string | null;
  scope?: 'all' | 'drafts_only';
  include_issued: boolean;
  confirm: boolean;
}

export interface NumberingApplyResponse {
  success: boolean;
  document_type: string;
  format_applied: string;
  prefix_applied: string;
  converted_count: number;
  skipped_count: number;
  next_sequence: number;
  message: string;
}
