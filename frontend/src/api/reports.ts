import { apiClient } from './client';

export type ReportType = 'sales' | 'purchases' | 'returns' | 'stock' | 'payments' | 'gst' | 'tax-summary';

export const getReportData = async (reportType: ReportType, startDate?: string, endDate?: string) => {
  const params: Record<string, string> = {};
  if (startDate) params.start_date = startDate;
  if (endDate) params.end_date = endDate;
  
  const { data } = await apiClient.get(`/reports/${reportType}`, { params });
  return data;
};

