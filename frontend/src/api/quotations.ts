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

export const getQuotationPdf = async (id: string): Promise<Blob> => {
  const { data } = await apiClient.get(`/quotations/${id}/pdf`, {
    responseType: 'blob',
  });
  return data;
};

export const previewQuotation = async (quotationData: QuotationCreate): Promise<Quotation> => {
  const { data } = await apiClient.post<Quotation>('/quotations/preview', quotationData);
  return data;
};

export const previewQuotationPdf = async (quotationData: QuotationCreate): Promise<Blob> => {
  const { data } = await apiClient.post('/quotations/preview-pdf', quotationData, {
    responseType: 'blob',
  });
  return data;
};
