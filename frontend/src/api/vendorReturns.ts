import { apiClient } from './client';
import type { Vendor } from '@/types/masterData';
import type { Product } from '@/types/masterData';

export interface VendorReturnItem {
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

export interface VendorReturn {
  id?: string;
  company_id: string;
  vendor_id: string;
  vendor_bill_id: string;
  return_number: string;
  return_date: string;
  status: string;
  notes?: string;
  total_amount: number;
  vendor?: Vendor;
  bill?: { bill_number: string };
  items: VendorReturnItem[];
}

export const getVendorReturns = async (
  search?: string, 
  vendorId?: string, 
  billId?: string
): Promise<{ items: VendorReturn[], total: number }> => {
  const params = new URLSearchParams();
  if (search) params.append('search', search);
  if (vendorId) params.append('vendor_id', vendorId);
  if (billId) params.append('vendor_bill_id', billId);
  
  const response = await apiClient.get(`/vendor-returns?${params.toString()}`);
  // Backend returns a plain array — normalise to { items, total }
  const raw = response.data;
  if (Array.isArray(raw)) {
    return { items: raw, total: raw.length };
  }
  return raw; // already paginated shape
};

export const getVendorReturn = async (id: string): Promise<VendorReturn> => {
  const response = await apiClient.get(`/vendor-returns/${id}`);
  return response.data;
};

export const createVendorReturn = async (data: any): Promise<VendorReturn> => {
  const response = await apiClient.post('/vendor-returns', data);
  return response.data;
};

export const previewVendorReturn = async (data: any): Promise<VendorReturn> => {
  const response = await apiClient.post('/vendor-returns/preview', data);
  return response.data;
};

export const cancelVendorReturn = async (id: string): Promise<VendorReturn> => {
  const response = await apiClient.post(`/vendor-returns/${id}/cancel`);
  return response.data;
};

export const downloadVendorReturnPdf = async (id: string, documentNumber: string): Promise<void> => {
  const response = await apiClient.get(`/vendor-returns/${id}/pdf`, {
    responseType: 'blob',
  });
  
  const blob = new Blob([response.data], { type: 'application/pdf' });
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', `VendorReturn_${documentNumber.replace('/', '_')}.pdf`);
  document.body.appendChild(link);
  link.click();
  link.parentNode?.removeChild(link);
  window.URL.revokeObjectURL(url);
};

export const getVendorReturnPdf = async (id: string): Promise<Blob> => {
  const response = await apiClient.get(`/vendor-returns/${id}/pdf`, {
    responseType: 'blob',
  });
  return new Blob([response.data], { type: 'application/pdf' });
};
