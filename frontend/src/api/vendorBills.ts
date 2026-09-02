import { apiClient } from './client';
import type { 
  VendorBillCreate, 
  VendorBillUpdate, 
  VendorBillResponse,
  VendorPaymentCreate,
  VendorPaymentResponse,
  PaginatedVendorBillResponse
} from '../types/vendorBill';

export const vendorBillsApi = {
  getVendorBills: async (params?: { page?: number; per_page?: number; search?: string; vendor_id?: string }): Promise<PaginatedVendorBillResponse> => {
    const response = await apiClient.get('/vendor-bills/', { params });
    return response.data;
  },

  getVendorBill: async (id: string): Promise<VendorBillResponse> => {
    const response = await apiClient.get(`/vendor-bills/${id}`);
    return response.data;
  },

  createVendorBill: async (data: VendorBillCreate): Promise<VendorBillResponse> => {
    const response = await apiClient.post('/vendor-bills/', data);
    return response.data;
  },

  updateVendorBill: async (id: string, data: VendorBillUpdate): Promise<VendorBillResponse> => {
    const response = await apiClient.put(`/vendor-bills/${id}`, data);
    return response.data;
  },

  deleteVendorBill: async (id: string): Promise<void> => {
    await apiClient.delete(`/vendor-bills/${id}`);
  },

  previewVendorBill: async (data: VendorBillCreate): Promise<VendorBillResponse> => {
    const response = await apiClient.post('/vendor-bills/preview', data);
    return response.data;
  },

  recordPayment: async (id: string, data: VendorPaymentCreate): Promise<VendorPaymentResponse> => {
    const response = await apiClient.post(`/vendor-bills/${id}/payments`, data);
    return response.data;
  },

  getPayments: async (id: string): Promise<VendorPaymentResponse[]> => {
    const response = await apiClient.get(`/vendor-bills/${id}/payments`);
    return response.data;
  },

  downloadPdf: async (id: string, billNumber: string): Promise<void> => {
    const response = await apiClient.get(`/vendor-bills/${id}/pdf`, {
      responseType: 'blob'
    });
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `VendorBill_${billNumber}.pdf`);
    document.body.appendChild(link);
    link.click();
    link.parentNode?.removeChild(link);
    window.URL.revokeObjectURL(url);
  },

  getPdf: async (id: string): Promise<Blob> => {
    const response = await apiClient.get(`/vendor-bills/${id}/pdf`, {
      responseType: 'blob'
    });
    return new Blob([response.data], { type: 'application/pdf' });
  }
};
