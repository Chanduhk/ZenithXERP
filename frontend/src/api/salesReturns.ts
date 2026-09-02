import { apiClient } from './client';
import type { Customer } from '@/types/masterData';
import type { Product } from '@/types/masterData';

export interface SalesReturnItem {
  id?: string;
  product_id: string;
  quantity: number;
  unit: string;
  rate: number;
  tax_rate: number;
  tax_amount?: number;
  total_amount?: number;
  product?: Product;
}

export interface SalesReturn {
  id?: string;
  company_id: string;
  customer_id: string;
  invoice_id: string;
  return_number: string;
  return_date: string;
  status: string;
  notes?: string;
  total_amount: number;
  customer?: Customer;
  invoice?: { invoice_number: string };
  items: SalesReturnItem[];
}

export const getSalesReturns = async (
  search?: string, 
  customerId?: string, 
  invoiceId?: string
): Promise<{ items: SalesReturn[], total: number }> => {
  const params = new URLSearchParams();
  if (search) params.append('search', search);
  if (customerId) params.append('customer_id', customerId);
  if (invoiceId) params.append('invoice_id', invoiceId);
  
  const response = await apiClient.get(`/sales-returns?${params.toString()}`);
  // Backend returns a plain array — normalise to { items, total }
  const raw = response.data;
  if (Array.isArray(raw)) {
    return { items: raw, total: raw.length };
  }
  return raw; // already paginated shape
};

export const getSalesReturn = async (id: string): Promise<SalesReturn> => {
  const response = await apiClient.get(`/sales-returns/${id}`);
  return response.data;
};

export const createSalesReturn = async (data: any): Promise<SalesReturn> => {
  const response = await apiClient.post('/sales-returns', data);
  return response.data;
};

export const previewSalesReturn = async (data: any): Promise<SalesReturn> => {
  const response = await apiClient.post('/sales-returns/preview', data);
  return response.data;
};

export const cancelSalesReturn = async (id: string): Promise<SalesReturn> => {
  const response = await apiClient.post(`/sales-returns/${id}/cancel`);
  return response.data;
};

export const downloadSalesReturnPdf = async (id: string, documentNumber: string): Promise<void> => {
  const response = await apiClient.get(`/sales-returns/${id}/pdf`, {
    responseType: 'blob',
  });
  
  const blob = new Blob([response.data], { type: 'application/pdf' });
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', `Return_${documentNumber.replace('/', '_')}.pdf`);
  document.body.appendChild(link);
  link.click();
  link.parentNode?.removeChild(link);
  window.URL.revokeObjectURL(url);
};

export const getSalesReturnPdf = async (id: string): Promise<Blob> => {
  const response = await apiClient.get(`/sales-returns/${id}/pdf`, {
    responseType: 'blob',
  });
  return new Blob([response.data], { type: 'application/pdf' });
};
