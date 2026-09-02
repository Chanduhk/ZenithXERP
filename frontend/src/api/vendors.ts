import { apiClient as api } from './client';
import type { Vendor, VendorCreate, VendorUpdate } from '../types/masterData';
import type { PaginatedResponse } from '../types/api';

export const vendorApi = {
  getAll: async (params: { page?: number; per_page?: number; search?: string }) => {
    const response = await api.get<PaginatedResponse<Vendor>>('/vendors/', { params });
    return response.data;
  },

  getById: async (id: string) => {
    const response = await api.get<Vendor>(`/vendors/${id}`);
    return response.data;
  },

  create: async (data: VendorCreate) => {
    const response = await api.post<Vendor>('/vendors/', data);
    return response.data;
  },

  update: async (id: string, data: VendorUpdate) => {
    const response = await api.put<Vendor>(`/vendors/${id}`, data);
    return response.data;
  },

  delete: async (id: string) => {
    await api.delete(`/vendors/${id}`);
  },
};
