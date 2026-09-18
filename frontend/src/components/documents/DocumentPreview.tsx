
import type { InvoiceDetailResponse as Invoice } from '@/types/invoice';
import type { Quotation } from '@/types/quotation';

import { DocumentShell } from './template/DocumentShell';
import type { DocumentData } from './template/types';
import { useQuery } from '@tanstack/react-query';
import { companiesApi } from '@/api/companies';
import { customerApi } from '@/api/customers';
import { useCompanyStore } from '@/stores/companyStore';

export function mapInvoiceToDocument(invoice: Invoice): DocumentData {
  const customerInfo = {
    name: invoice.customer?.name || 'Customer',
    customer_code: invoice.customer?.customer_code,
    gstin: invoice.customer?.gstin,
    // Add additional fields if they become available in Invoice response
  };

  const documentItems = (invoice.items || []).map(item => ({
    description: item.description,
    quantity: item.quantity,
    unit: item.unit,
    rate: item.rate,
    discount_amount: item.discount_amount,
    tax_rate: item.tax_rate,
    cgst_amount: item.cgst_amount,
    sgst_amount: item.sgst_amount,
    igst_amount: item.igst_amount,
    total: item.total,
    hsn_code: item.hsn_code
  }));

  const lastPayment = (invoice.payments && invoice.payments.length > 0) 
    ? invoice.payments[invoice.payments.length - 1] 
    : null;

  return {
    type: 'invoice',
    documentNumber: invoice.invoice_number,
    documentDate: invoice.invoice_date || undefined,
    validUntilOrDueDate: invoice.due_date || undefined,
    status: invoice.status,
    customer: customerInfo,
    items: documentItems,
    subtotal: invoice.subtotal,
    taxableAmount: (invoice as any).taxable_amount !== undefined ? (invoice as any).taxable_amount : (invoice.subtotal - (invoice.discount_amount || 0)),
    taxTotal: (invoice.cgst_total + invoice.sgst_total + invoice.igst_total),
    discount: invoice.discount_amount,
    grandTotal: invoice.grand_total,
    cgstTotal: invoice.cgst_total,
    sgstTotal: invoice.sgst_total,
    igstTotal: invoice.igst_total,
    roundOff: invoice.round_off,
    amountPaid: invoice.amount_paid,
    balanceDue: invoice.balance_due,
    paymentMethod: lastPayment?.payment_method,
    paymentReferenceNumber: lastPayment?.reference_number,
    amountInWords: invoice.amount_in_words || undefined,
    terms: invoice.terms_and_conditions || undefined,
    notes: invoice.notes || undefined,
    raw: invoice
  };
}

export function mapQuotationToDocument(quotation: Quotation): DocumentData {
  const customerInfo = {
    name: quotation.customer?.name || 'Customer',
    customer_code: quotation.customer?.customer_code,
    // Add additional fields if they become available
  };

  const items = quotation.rooms?.flatMap(r => r.line_items) || [];
  const documentItems = items.map(item => ({
    description: item.description,
    quantity: item.quantity,
    unit: item.unit,
    rate: item.unit_price, // map unit_price to rate
    tax_rate: item.tax_rate,
    total: item.total
  }));

  return {
    type: 'quotation',
    documentNumber: quotation.document_number,
    documentDate: quotation.document_date || undefined,
    validUntilOrDueDate: quotation.valid_until || undefined,
    status: quotation.status,
    customer: customerInfo,
    items: documentItems,
    subtotal: quotation.subtotal,
    taxableAmount: (quotation as any).taxable_amount !== undefined ? (quotation as any).taxable_amount : (quotation.subtotal - (quotation.discount || 0)),
    taxTotal: quotation.tax_total,
    discount: quotation.discount,
    grandTotal: quotation.grand_total,
    cgstTotal: (quotation as any).cgst_total,
    sgstTotal: (quotation as any).sgst_total,
    igstTotal: (quotation as any).igst_total,
    roundOff: (quotation as any).round_off,
    terms: quotation.terms_and_conditions || undefined,
    notes: quotation.notes || undefined,
    raw: quotation
  };
}

export function DocumentPreview({ data }: { data: DocumentData }) {
  // Use the global company store to get the ACTIVE company
  const { activeCompany } = useCompanyStore();

  // We can still optionally fetch the list to fallback if somehow activeCompany isn't set, 
  // but activeCompany from store is the authoritative source.
  const { data: companies, isLoading: companyLoading } = useQuery({
    queryKey: ['companies'],
    queryFn: companiesApi.getCompanies,
    enabled: !activeCompany,
  });

  // Authoritative company is the active company from the store.
  // Fallback to the first company from API only if store is empty.
  const authoritativeCompany = activeCompany || (companies && companies.length > 0 ? companies[0] : undefined);

  // Fetch full customer details
  const { data: fullCustomer, isLoading: customerLoading } = useQuery({
    queryKey: ['customer', data.raw.customer_id],
    queryFn: () => customerApi.getById(data.raw.customer_id),
    enabled: !!data.raw.customer_id,
  });

  // Inject company and full customer into data
  const company = authoritativeCompany || data.company;
  const enrichedData = {
    ...data,
    // CRITICAL: Overwrite any stale document company with the authoritative active company
    company: company,
    customer: fullCustomer || data.customer,
    terms: data.terms || (data.type === 'invoice' ? (company as any)?.invoice_terms_and_conditions : (company as any)?.quotation_terms_and_conditions) || undefined
  };

  if ((!activeCompany && companyLoading) || customerLoading) {
    return <div className="p-8 text-center text-slate-500">Loading document data...</div>;
  }

  return (
    <div className="w-full">
      <DocumentShell data={enrichedData} />
    </div>
  );
}
