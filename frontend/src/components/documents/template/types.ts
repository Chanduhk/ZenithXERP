export interface CustomerInfo {
  name: string;
  customer_code?: string | null;
  address?: string | null;
  city?: string | null;
  state?: string | null;
  pincode?: string | null;
  phone?: string | null;
  email?: string | null;
  website?: string | null;
  gstin?: string | null;
  
  // Extra fields from masterData Customer
  billing_address_line1?: string | null;
  billing_address_line2?: string | null;
  billing_city?: string | null;
  billing_state?: string | null;
  billing_pincode?: string | null;
  
  shipping_address_line1?: string | null;
  shipping_address_line2?: string | null;
  shipping_city?: string | null;
  shipping_state?: string | null;
  shipping_pincode?: string | null;
}

export interface DocumentItem {
  description: string;
  quantity: number;
  unit?: string | null;
  rate: number;
  discount_amount?: number;
  tax_rate?: number;
  cgst_rate?: number;
  cgst_amount?: number;
  sgst_rate?: number;
  sgst_amount?: number;
  igst_rate?: number;
  igst_amount?: number;
  total: number;
  hsn_code?: string | null;
  hsn_sac?: string | null;
}

export interface CompanyInfo {
  id?: string;
  name: string;
  legal_name?: string | null;
  tagline?: string | null;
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
  logo_path?: string | null;
  logo_url?: string | null;
  bank_name?: string | null;
  bank_branch?: string | null;
  account_number?: string | null;
  account_type?: string | null;
  ifsc_code?: string | null;
  upi_id?: string | null;
  quotation_terms_and_conditions?: string | null;
  thank_you_message?: string | null;
}

export interface DocumentData {
  type: 'invoice' | 'quotation';
  documentTitle?: string;
  documentNumber: string;
  documentDate: string | undefined;
  validUntilOrDueDate: string | undefined;
  status: string;
  placeOfSupply?: string | null;
  isInterState?: boolean;
  
  // Company details
  company?: CompanyInfo;
  
  // Customer details
  customer: CustomerInfo;
  
  // Items array
  items: DocumentItem[];
  
  // Totals
  subtotal: number;
  taxableAmount?: number;
  taxTotal: number;
  discount: number;
  grandTotal: number;
  
  // Specific tax components (optional if not applicable/zero)
  cgstTotal?: number;
  sgstTotal?: number;
  igstTotal?: number;
  roundOff?: number;
  
  // Payment info (Invoice only)
  amountPaid?: number;
  balanceDue?: number;
  paymentMethod?: string | null;
  paymentReferenceNumber?: string | null;
  
  // Extra fields
  amountInWords?: string;
  terms?: string | undefined;
  notes?: string | undefined;
  
  // Raw object backup (for edge cases)
  raw: any;
}

