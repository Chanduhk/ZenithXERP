import { apiClient as api } from './client';
import type { Customer, CustomerCreate, CustomerUpdate } from '../types/masterData';
import type { PaginatedResponse } from '../types/api';

export const customerApi = {
  getAll: async (params: { page?: number; per_page?: number; search?: string }) => {
    const response = await api.get<PaginatedResponse<Customer>>('/customers/', { params });
    return response.data;
  },

  getById: async (id: string) => {
    const response = await api.get<Customer>(`/customers/${id}`);
    return response.data;
  },

  create: async (data: CustomerCreate) => {
    const response = await api.post<Customer>('/customers/', data);
    return response.data;
  },

  update: async (id: string, data: CustomerUpdate) => {
    const response = await api.put<Customer>(`/customers/${id}`, data);
    return response.data;
  },

  delete: async (id: string) => {
    await api.delete(`/customers/${id}`);
  },
};
