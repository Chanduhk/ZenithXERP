import { apiClient } from './client';
import type { Quotation, QuotationCreate, QuotationUpdate, QuotationListResponse } from '../types/quotation';

export const getQuotations = async (searchTerm?: string): Promise<QuotationListResponse> => {
  const params = searchTerm ? { search: searchTerm } : undefined;
  const { data } = await apiClient.get<QuotationListResponse>('/quotations', { params });
  return data;
};

export const getQuotation = async (id: string): Promise<Quotation> => {
  const { data } = await apiClient.get<Quotation>(`/quotations/${id}`);
  return data;
};

export const createQuotation = async (quotationData: QuotationCreate): Promise<Quotation> => {
  const { data } = await apiClient.post<Quotation>('/quotations', quotationData);
  return data;
};

export const updateQuotation = async (id: string, quotationData: QuotationUpdate): Promise<Quotation> => {
  const { data } = await apiClient.put<Quotation>(`/quotations/${id}`, quotationData);
  return data;
};

export const deleteQuotation = async (id: string): Promise<void> => {
  await apiClient.delete(`/quotations/${id}`);
};

export const duplicateQuotation = async (id: string): Promise<Quotation> => {
  const { data } = await apiClient.post<Quotation>(`/quotations/${id}/duplicate`);
  return data;
};

export const convertQuotationToInvoice = async (id: string): Promise<any> => { // Returns Invoice, but we might not have Invoice type yet
  const { data } = await apiClient.post(`/quotations/${id}/convert-to-invoice`);
  return data;
};

export const previewQuotation = async (quotationData: QuotationCreate): Promise<Quotation> => {
  const { data } = await apiClient.post<Quotation>('/quotations/preview', quotationData);
  return data;
};

export const getPdfBlob = async (id: string): Promise<Blob> => {
  const response = await apiClient.get(`/quotations/${id}/pdf`, { responseType: 'blob' });
  return new Blob([response.data], { type: 'application/pdf' });
};

export const downloadPdf = async (id: string, fileName: string): Promise<void> => {
  const blob = await getPdfBlob(id);
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', fileName);
  document.body.appendChild(link);
  link.click();
  link.parentNode?.removeChild(link);
  setTimeout(() => window.URL.revokeObjectURL(url), 100);
};

export const getShareLink = async (id: string): Promise<{ share_url: string; expires_at: string }> => {
  const { data } = await apiClient.post<{ share_url: string; expires_at: string }>(`/quotations/${id}/share-link`);
  return data;
};

