
import type { InvoiceDetailResponse as Invoice } from '@/types/invoice';
import type { Quotation } from '@/types/quotation';

import { DocumentShell } from './template/DocumentShell';
import type { DocumentData } from './template/types';
import { useQuery } from '@tanstack/react-query';
import { companiesApi } from '@/api/companies';
import { customerApi } from '@/api/customers';
import { useCompanyStore } from '@/stores/companyStore';

export function mapInvoiceToDocument(invoice: Invoice): DocumentData {
  const rawCust = (invoice.customer as any) || {};
  const customerInfo = {
    name: rawCust.name || 'Customer',
    customer_code: rawCust.customer_code,
    gstin: rawCust.gstin,
    pan: rawCust.pan,
    phone: rawCust.phone || rawCust.mobile,
    email: rawCust.email,
    website: rawCust.website,
    address: rawCust.address,
    city: rawCust.city,
    state: rawCust.state,
    pincode: rawCust.pincode,
    billing_address_line1: rawCust.billing_address_line1 || rawCust.address,
    billing_address_line2: rawCust.billing_address_line2,
    billing_city: rawCust.billing_city || rawCust.city,
    billing_state: rawCust.billing_state || rawCust.state,
    billing_pincode: rawCust.billing_pincode || rawCust.pincode,
    shipping_address_line1: rawCust.shipping_address_line1,
    shipping_address_line2: rawCust.shipping_address_line2,
    shipping_city: rawCust.shipping_city,
    shipping_state: rawCust.shipping_state,
    shipping_pincode: rawCust.shipping_pincode,
  };

  const isInterState = Boolean(
    (invoice as any).is_inter_state ||
    ((invoice as any).igst_total && (invoice as any).igst_total > 0) ||
    ((invoice as any).items || []).some((i: any) => (i.igst_rate && i.igst_rate > 0) || (i.igst_amount && i.igst_amount > 0))
  );
  
  // Decide document title dynamically
  const invoiceType = String((invoice as any).invoice_type || '').toLowerCase();
  let documentTitle = 'TAX INVOICE';
  if (invoiceType.includes('proforma')) {
    documentTitle = 'PROFORMA INVOICE';
  } else if (invoiceType.includes('credit_note')) {
    documentTitle = 'CREDIT NOTE';
  } else if (invoiceType.includes('debit_note')) {
    documentTitle = 'DEBIT NOTE';
  } else if (invoiceType.includes('delivery_challan')) {
    documentTitle = 'DELIVERY CHALLAN';
  } else if (invoiceType.includes('payment_receipt') || invoiceType.includes('receipt')) {
    documentTitle = 'PAYMENT RECEIPT';
  } else if (invoiceType.includes('work_order')) {
    documentTitle = 'WORK ORDER';
  } else if (invoiceType.includes('bill_of_supply')) {
    documentTitle = 'BILL OF SUPPLY';
  }

  const documentItems = (invoice.items || []).map((item: any) => {
    const taxRate = item.tax_rate || 0;
    const cgstRate = isInterState ? 0 : (item.cgst_rate !== undefined ? item.cgst_rate : taxRate / 2);
    const sgstRate = isInterState ? 0 : (item.sgst_rate !== undefined ? item.sgst_rate : taxRate / 2);
    const igstRate = isInterState ? (item.igst_rate !== undefined ? item.igst_rate : taxRate) : 0;
    const hsn = item.hsn_code || (item as any).sac_code || null;

    return {
      description: item.description,
      quantity: item.quantity,
      unit: item.unit,
      rate: item.rate,
      discount_amount: item.discount_amount,
      tax_rate: taxRate,
      cgst_rate: cgstRate,
      cgst_amount: item.cgst_amount,
      sgst_rate: sgstRate,
      sgst_amount: item.sgst_amount,
      igst_rate: igstRate,
      igst_amount: item.igst_amount,
      total: item.total,
      hsn_code: hsn,
      hsn_sac: hsn
    };
  });

  const lastPayment = (invoice.payments && invoice.payments.length > 0) 
    ? invoice.payments[invoice.payments.length - 1] 
    : null;

  let placeOfSupply = (invoice as any).place_of_supply || customerInfo.billing_state || customerInfo.state || undefined;
  if (placeOfSupply && customerInfo.gstin && customerInfo.gstin.length >= 2 && /^\d{2}/.test(customerInfo.gstin) && !placeOfSupply.includes('(')) {
    placeOfSupply = `${placeOfSupply} (${customerInfo.gstin.slice(0, 2)})`;
  }

  const cgstSum = documentItems.reduce((acc: number, i: any) => acc + (i.cgst_amount || 0), 0);
  const sgstSum = documentItems.reduce((acc: number, i: any) => acc + (i.sgst_amount || 0), 0);
  const igstSum = documentItems.reduce((acc: number, i: any) => acc + (i.igst_amount || 0), 0);

  const cgstTotal = invoice.cgst_total !== undefined && invoice.cgst_total !== null && invoice.cgst_total > 0
    ? invoice.cgst_total 
    : (isInterState ? 0 : cgstSum);
  const sgstTotal = invoice.sgst_total !== undefined && invoice.sgst_total !== null && invoice.sgst_total > 0
    ? invoice.sgst_total 
    : (isInterState ? 0 : sgstSum);
  const igstTotal = invoice.igst_total !== undefined && invoice.igst_total !== null && invoice.igst_total > 0
    ? invoice.igst_total 
    : (isInterState ? igstSum : 0);

  return {
    type: 'invoice',
    documentTitle,
    documentNumber: invoice.invoice_number,
    documentDate: invoice.invoice_date || undefined,
    validUntilOrDueDate: invoice.due_date || undefined,
    status: invoice.status,
    placeOfSupply,
    isInterState,
    customer: customerInfo,
    items: documentItems,
    subtotal: invoice.subtotal,
    taxableAmount: (invoice as any).taxable_amount !== undefined ? (invoice as any).taxable_amount : (invoice.subtotal - (invoice.discount_amount || 0)),
    taxTotal: (cgstTotal + sgstTotal + igstTotal),
    discount: invoice.discount_amount,
    grandTotal: invoice.grand_total,
    cgstTotal,
    sgstTotal,
    igstTotal,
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
  const isInterState = Boolean((quotation as any).is_inter_state || ((quotation as any).igst_total && (quotation as any).igst_total > 0));

  // Decide document title dynamically
  const docType = (quotation as any).document_type;
  let documentTitle = 'QUOTE';
  if (docType === 'estimate') {
    documentTitle = 'ESTIMATE';
  } else if (docType === 'boq') {
    documentTitle = 'BOQ';
  } else {
    documentTitle = 'QUOTE';
  }

  const rawCust = (quotation.customer as any) || {};
  const customerInfo = {
    name: rawCust.name || 'Customer',
    customer_code: rawCust.customer_code,
    gstin: rawCust.gstin,
    pan: rawCust.pan,
    phone: rawCust.phone || rawCust.mobile,
    email: rawCust.email,
    website: rawCust.website,
    address: rawCust.address,
    city: rawCust.city,
    state: rawCust.state,
    pincode: rawCust.pincode,
    billing_address_line1: rawCust.billing_address_line1 || rawCust.address,
    billing_address_line2: rawCust.billing_address_line2,
    billing_city: rawCust.billing_city || rawCust.city,
    billing_state: rawCust.billing_state || rawCust.state,
    billing_pincode: rawCust.billing_pincode || rawCust.pincode,
    shipping_address_line1: rawCust.shipping_address_line1,
    shipping_address_line2: rawCust.shipping_address_line2,
    shipping_city: rawCust.shipping_city,
    shipping_state: rawCust.shipping_state,
    shipping_pincode: rawCust.shipping_pincode,
  };

  const items = (quotation.rooms?.flatMap(r => (r.line_items || (r as any).items || [])) || (quotation as any).items || []).filter(Boolean);
  const documentItems = items.map((item: any) => {
    const taxRate = item.tax_rate || 0;
    const cgstRate = isInterState ? 0 : taxRate / 2;
    const sgstRate = isInterState ? 0 : taxRate / 2;
    const igstRate = isInterState ? taxRate : 0;
    const lineTotal = item.total || (item.quantity * item.unit_price);
    const cgstAmount = isInterState ? 0 : (taxRate > 0 ? (lineTotal * (taxRate / 2)) / 100 : 0);
    const sgstAmount = isInterState ? 0 : (taxRate > 0 ? (lineTotal * (taxRate / 2)) / 100 : 0);
    const igstAmount = isInterState ? (taxRate > 0 ? (lineTotal * taxRate) / 100 : 0) : 0;
    const hsn = (item as any).hsn_code || (item as any).hsn_sac || null;

    return {
      description: item.description,
      quantity: item.quantity,
      unit: item.unit,
      rate: item.unit_price, // map unit_price to rate
      tax_rate: taxRate,
      cgst_rate: cgstRate,
      cgst_amount: cgstAmount,
      sgst_rate: sgstRate,
      sgst_amount: sgstAmount,
      igst_rate: igstRate,
      igst_amount: igstAmount,
      total: lineTotal,
      hsn_code: hsn,
      hsn_sac: hsn
    };
  });

  let placeOfSupply = (quotation as any).place_of_supply || customerInfo.billing_state || customerInfo.state || undefined;
  if (placeOfSupply && customerInfo.gstin && customerInfo.gstin.length >= 2 && /^\d{2}/.test(customerInfo.gstin) && !placeOfSupply.includes('(')) {
    placeOfSupply = `${placeOfSupply} (${customerInfo.gstin.slice(0, 2)})`;
  }

  const cgstSum = documentItems.reduce((acc: number, i: any) => acc + (i.cgst_amount || 0), 0);
  const sgstSum = documentItems.reduce((acc: number, i: any) => acc + (i.sgst_amount || 0), 0);
  const igstSum = documentItems.reduce((acc: number, i: any) => acc + (i.igst_amount || 0), 0);

  const cgstTotal = (quotation as any).cgst_total !== undefined && (quotation as any).cgst_total !== null && (quotation as any).cgst_total > 0
    ? (quotation as any).cgst_total 
    : (isInterState ? 0 : cgstSum);
  const sgstTotal = (quotation as any).sgst_total !== undefined && (quotation as any).sgst_total !== null && (quotation as any).sgst_total > 0
    ? (quotation as any).sgst_total 
    : (isInterState ? 0 : sgstSum);
  const igstTotal = (quotation as any).igst_total !== undefined && (quotation as any).igst_total !== null && (quotation as any).igst_total > 0
    ? (quotation as any).igst_total 
    : (isInterState ? igstSum : 0);

  return {
    type: 'quotation',
    documentTitle,
    documentNumber: quotation.document_number,
    documentDate: quotation.document_date || undefined,
    validUntilOrDueDate: quotation.valid_until || undefined,
    status: quotation.status,
    placeOfSupply,
    isInterState,
    customer: customerInfo,
    items: documentItems,
    subtotal: quotation.subtotal,
    taxableAmount: (quotation as any).taxable_amount !== undefined ? (quotation as any).taxable_amount : (quotation.subtotal - (quotation.discount || 0)),
    taxTotal: quotation.tax_total !== undefined && quotation.tax_total !== null ? quotation.tax_total : (cgstTotal + sgstTotal + igstTotal),
    discount: quotation.discount,
    grandTotal: quotation.grand_total,
    cgstTotal,
    sgstTotal,
    igstTotal,
    roundOff: (quotation as any).round_off,
    terms: quotation.terms_and_conditions || undefined,
    notes: quotation.notes || undefined,
    raw: quotation
  };
}

export function DocumentPreview({ data }: { data: DocumentData }) {
  // Use the global company store to get the ACTIVE company
  const { activeCompany } = useCompanyStore();

  const { data: companies, isLoading: companyLoading } = useQuery({
    queryKey: ['companies'],
    queryFn: companiesApi.getCompanies,
    enabled: !activeCompany,
  });

  const authoritativeCompany = activeCompany || (companies && companies.length > 0 ? companies[0] : undefined);

  // Fetch full customer details
  const { data: fullCustomer, isLoading: customerLoading } = useQuery({
    queryKey: ['customer', data.raw.customer_id],
    queryFn: () => customerApi.getById(data.raw.customer_id),
    enabled: !!data.raw.customer_id,
  });

  // Inject company and full customer into data
  const company = authoritativeCompany || data.company;
  const mergedCustomer = fullCustomer ? { ...data.customer, ...fullCustomer } : data.customer;
  const placeOfSupply = data.placeOfSupply || mergedCustomer?.billing_state || mergedCustomer?.state || company?.state || undefined;

  const enrichedData: DocumentData = {
    ...data,
    company: company,
    customer: mergedCustomer,
    placeOfSupply,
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

