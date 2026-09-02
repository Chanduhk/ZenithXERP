export const InvoiceType = {
  TAX_INVOICE: 'tax_invoice',
  PROFORMA: 'proforma',
  CREDIT_NOTE: 'credit_note',
  DEBIT_NOTE: 'debit_note',
  BILL_OF_SUPPLY: 'bill_of_supply',
} as const;
export type InvoiceType = typeof InvoiceType[keyof typeof InvoiceType];

export const InvoiceStatus = {
  DRAFT: 'draft',
  SENT: 'sent',
  PARTIALLY_PAID: 'partially_paid',
  PAID: 'paid',
  OVERDUE: 'overdue',
  CANCELLED: 'cancelled',
  POSTED: 'posted',
} as const;
export type InvoiceStatus = typeof InvoiceStatus[keyof typeof InvoiceStatus];

export const PaymentMethod = {
  CASH: 'cash',
  UPI: 'upi',
  BANK_TRANSFER: 'bank_transfer',
  NEFT: 'neft',
  RTGS: 'rtgs',
  IMPS: 'imps',
  CHEQUE: 'cheque',
  CREDIT_CARD: 'credit_card',
  DEBIT_CARD: 'debit_card',
  WALLET: 'wallet',
} as const;
export type PaymentMethod = typeof PaymentMethod[keyof typeof PaymentMethod];

export interface InvoiceItemResponse {
  id: string;
  product_id: string | null;
  service_id: string | null;
  description: string;
  quantity: number;
  unit: string;
  rate: number;
  discount_percent: number;
  discount_amount: number;
  hsn_code: string | null;
  sac_code: string | null;
  tax_rate: number;
  taxable_amount: number;
  cgst_amount: number;
  sgst_amount: number;
  igst_amount: number;
  cess_amount: number;
  total: number;
  sort_order: number;
}

export interface PaymentResponse {
  id: string;
  payment_date: string;
  amount: number;
  payment_method: PaymentMethod;
  reference_number: string | null;
  remarks: string | null;
  notes: string | null;
}

export interface CustomerBrief {
  id: string;
  name: string;
  customer_code: string | null;
  gstin?: string | null;
}

export interface InvoiceBase {
  id: string;
  invoice_number: string;
  invoice_type: InvoiceType;
  status: InvoiceStatus;
  invoice_date: string;
  due_date: string | null;
  customer_id: string;
  project_id: string | null;
  quotation_id: string | null;
  billing_stage_id: string | null;
  original_invoice_id: string | null;
  
  place_of_supply: string | null;
  is_inter_state: boolean;
  reverse_charge: boolean;
  
  subtotal: number;
  discount_amount: number;
  cgst_total: number;
  sgst_total: number;
  igst_total: number;
  cess_total: number;
  round_off: number;
  grand_total: number;
  amount_in_words: string | null;
  amount_paid: number;
  balance_due: number;
  payment_terms: string;
  
  salesperson: string | null;
  terms_and_conditions: string | null;
  notes: string | null;
  reference_number: string | null;
  
  eway_bill_number: string | null;
  eway_bill_date: string | null;
}

export interface InvoiceListResponse extends InvoiceBase {
  customer: CustomerBrief | null;
}

export interface InvoiceDetailResponse extends InvoiceBase {
  customer: CustomerBrief | null;
  items: InvoiceItemResponse[];
  payments: PaymentResponse[];
}

export interface InvoiceItemCreate {
  product_id?: string | null;
  service_id?: string | null;
  description: string;
  quantity: number;
  unit?: string;
  rate: number;
  tax_rate?: number;
  hsn_code?: string | null;
  sac_code?: string | null;
}

export interface InvoiceCreate {
  customer_id: string;
  invoice_number?: string | null;
  invoice_type?: InvoiceType;
  invoice_date?: string | null;
  due_date?: string | null;
  payment_terms?: string;
  
  project_id?: string | null;
  quotation_id?: string | null;
  billing_stage_id?: string | null;
  original_invoice_id?: string | null;
  
  place_of_supply?: string | null;
  reverse_charge?: boolean;
  
  salesperson?: string | null;
  terms_and_conditions?: string | null;
  notes?: string | null;
  reference_number?: string | null;
  
  eway_bill_number?: string | null;
  eway_bill_date?: string | null;
  
  items: InvoiceItemCreate[];
  
  amount_paid?: number | null;
  payment_method?: PaymentMethod | null;
  payment_date?: string | null;
  payment_reference_number?: string | null;
  payment_remarks?: string | null;
}

export interface InvoiceUpdate {
  customer_id?: string | null;
  invoice_number?: string | null;
  invoice_type?: InvoiceType | null;
  invoice_date?: string | null;
  due_date?: string | null;
  payment_terms?: string | null;
  
  project_id?: string | null;
  quotation_id?: string | null;
  billing_stage_id?: string | null;
  original_invoice_id?: string | null;
  
  place_of_supply?: string | null;
  reverse_charge?: boolean | null;
  
  salesperson?: string | null;
  terms_and_conditions?: string | null;
  notes?: string | null;
  reference_number?: string | null;
  
  eway_bill_number?: string | null;
  eway_bill_date?: string | null;
  
  items?: InvoiceItemCreate[] | null;
  
  amount_paid?: number | null;
  payment_method?: PaymentMethod | null;
  payment_date?: string | null;
  payment_reference_number?: string | null;
  payment_remarks?: string | null;
}

export interface PaymentCreate {
  amount: number;
  payment_date: string;
  payment_method?: PaymentMethod;
  reference_number?: string | null;
  remarks?: string | null;
  notes?: string | null;
}

export interface InvoicePaginatedResponse {
  items: InvoiceListResponse[];
  total: number;
  page: number;
  per_page: number;
}
