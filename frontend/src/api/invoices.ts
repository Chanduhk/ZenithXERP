import { apiClient } from './client';
import type {
  InvoicePaginatedResponse,
  InvoiceDetailResponse,
  InvoiceCreate,
  InvoiceUpdate,
  PaymentCreate,
  PaymentResponse,
  InvoiceStatus,
  InvoiceType
} from '../types/invoice';

export interface GetInvoicesParams {
  page?: number;
  per_page?: number;
  search?: string;
  status?: InvoiceStatus;
  invoice_type?: InvoiceType;
  customer_id?: string;
  project_id?: string;
  date_from?: string;
  date_to?: string;
}

export const getInvoices = async (params?: GetInvoicesParams): Promise<InvoicePaginatedResponse> => {
  const { data } = await apiClient.get<InvoicePaginatedResponse>('/invoices', { params });
  return data;
};

export const getInvoice = async (id: string): Promise<InvoiceDetailResponse> => {
  const { data } = await apiClient.get<InvoiceDetailResponse>(`/invoices/${id}`);
  return data;
};

export const createInvoice = async (invoiceData: InvoiceCreate): Promise<InvoiceDetailResponse> => {
  const { data } = await apiClient.post<InvoiceDetailResponse>('/invoices', invoiceData);
  return data;
};

export const updateInvoice = async (id: string, invoiceData: InvoiceUpdate): Promise<InvoiceDetailResponse> => {
  const { data } = await apiClient.put<InvoiceDetailResponse>(`/invoices/${id}`, invoiceData);
  return data;
};

export const deleteInvoice = async (id: string): Promise<void> => {
  await apiClient.delete(`/invoices/${id}`);
};

export const createInvoiceFromQuotation = async (quotationId: string, additionalData?: any): Promise<InvoiceDetailResponse> => {
  const { data } = await apiClient.post<InvoiceDetailResponse>(`/invoices/from-quotation/${quotationId}`, additionalData || {});
  return data;
};

export const recordPayment = async (invoiceId: string, paymentData: PaymentCreate): Promise<PaymentResponse> => {
  const { data } = await apiClient.post<PaymentResponse>(`/invoices/${invoiceId}/payments`, paymentData);
  return data;
};

export const getPaymentHistory = async (invoiceId: string): Promise<PaymentResponse[]> => {
  const { data } = await apiClient.get<PaymentResponse[]>(`/invoices/${invoiceId}/payments`);
  return data;
};

export const getInvoicePdf = async (id: string): Promise<Blob> => {
  const { data } = await apiClient.get(`/invoices/${id}/pdf`, {
    responseType: 'blob',
  });
  return data;
};

export const previewInvoice = async (invoiceData: InvoiceCreate): Promise<InvoiceDetailResponse> => {
  const { data } = await apiClient.post<InvoiceDetailResponse>('/invoices/preview', invoiceData);
  return data;
};

export const previewInvoicePdf = async (invoiceData: InvoiceCreate): Promise<Blob> => {
  const { data } = await apiClient.post('/invoices/preview-pdf', invoiceData, {
    responseType: 'blob',
  });
  return data;
};
