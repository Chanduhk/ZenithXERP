import { apiClient as api } from './client';
import type { Product, ProductCreate, ProductUpdate } from '../types/masterData';
import type { PaginatedResponse } from '../types/api';

export const productApi = {
  getAll: async (params: { page?: number; per_page?: number; search?: string }) => {
    const response = await api.get<PaginatedResponse<Product>>('/products/', { params });
    return response.data;
  },

  getById: async (id: string) => {
    const response = await api.get<Product>(`/products/${id}`);
    return response.data;
  },

  create: async (data: ProductCreate) => {
    const response = await api.post<Product>('/products/', data);
    return response.data;
  },

  update: async (id: string, data: ProductUpdate) => {
    const response = await api.put<Product>(`/products/${id}`, data);
    return response.data;
  },

  delete: async (id: string) => {
    await api.delete(`/products/${id}`);
  },
};
