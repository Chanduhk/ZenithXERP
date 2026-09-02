import { apiClient } from './client';
import type { Company } from '@/types/company';

export const companiesApi = {
  getCompanies: async (): Promise<Company[]> => {
    const response = await apiClient.get<Company[]>('/companies/');
    return response.data;
  },
  createCompany: async (data: Partial<Company>): Promise<Company> => {
    const response = await apiClient.post<Company>('/companies/', data);
    return response.data;
  },
  updateCompany: async (id: string, data: Partial<Company>): Promise<Company> => {
    const response = await apiClient.put<Company>(`/companies/${id}`, data);
    return response.data;
  },
  deleteCompany: async (id: string): Promise<void> => {
    await apiClient.delete(`/companies/${id}`);
  },
  uploadLogo: async (id: string, file: File): Promise<Company> => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await apiClient.post<Company>(`/companies/${id}/logo`, formData);
    return response.data;
  }
};
