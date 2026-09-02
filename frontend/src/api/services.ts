import { apiClient as api } from './client';
import type { Service, ServiceCreate, ServiceUpdate } from '../types/masterData';
import type { PaginatedResponse } from '../types/api';

export const serviceApi = {
  getAll: async (params: { page?: number; per_page?: number; search?: string }) => {
    const response = await api.get<PaginatedResponse<Service>>('/services/', { params });
    return response.data;
  },

  getById: async (id: string) => {
    const response = await api.get<Service>(`/services/${id}`);
    return response.data;
  },

  create: async (data: ServiceCreate) => {
    const response = await api.post<Service>('/services/', data);
    return response.data;
  },

  update: async (id: string, data: ServiceUpdate) => {
    const response = await api.put<Service>(`/services/${id}`, data);
    return response.data;
  },

  delete: async (id: string) => {
    await api.delete(`/services/${id}`);
  },
};
