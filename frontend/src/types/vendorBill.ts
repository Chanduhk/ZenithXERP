export interface VendorBillItemBase {
  product_id: string;
  description?: string;
  quantity: number;
  uom: string;
  purchase_cost: number;
  tax_rate: number;
}

export interface VendorBillItemCreate extends VendorBillItemBase {}

export interface VendorBillItemResponse extends VendorBillItemBase {
  id: string;
  product_name?: string;
  tax_amount: number;
  total_amount: number;
}

export interface VendorBillBase {
  vendor_id: string;
  bill_number: string;
  bill_date: string;
  due_date?: string;
  reference_number?: string;
  supplier_gstin?: string;
  attachment_path?: string;
  notes?: string;
  credit_amount: number;
  debit_amount: number;
  payment_status: 'paid' | 'partially_paid' | 'unpaid';
}

export interface VendorBillCreate extends VendorBillBase {
  items: VendorBillItemCreate[];
}

export interface VendorBillUpdate extends Partial<VendorBillBase> {
  items?: VendorBillItemCreate[];
}

export interface VendorBillResponse extends VendorBillBase {
  id: string;
  company_id: string;
  vendor_name?: string;
  status: string;
  taxable_amount: number;
  tax_amount: number;
  total_amount: number;
  amount_paid: number;
  balance_due: number;
  items: VendorBillItemResponse[];
  created_at: string;
  updated_at: string;
}

export interface VendorPaymentBase {
  payment_date: string;
  amount: number;
  payment_method: string;
  reference_number?: string;
  notes?: string;
}

export interface VendorPaymentCreate extends VendorPaymentBase {}

export interface VendorPaymentResponse extends VendorPaymentBase {
  id: string;
  vendor_id: string;
  vendor_bill_id: string;
  created_at: string;
}

export interface PaginatedVendorBillResponse {
  items: VendorBillResponse[];
  total: number;
  page: number;
  per_page: number;
  pages: number;
}
