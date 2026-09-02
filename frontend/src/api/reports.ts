import { apiClient } from './client';

export type ReportType = 'sales' | 'purchases' | 'returns' | 'stock' | 'payments' | 'gst' | 'tax-summary';

export const getReportData = async (reportType: ReportType, startDate?: string, endDate?: string) => {
  const params: Record<string, string> = {};
  if (startDate) params.start_date = startDate;
  if (endDate) params.end_date = endDate;
  
  const { data } = await apiClient.get(`/reports/${reportType}`, { params });
  return data;
};

export const getReportPdf = async (reportType: ReportType, startDate?: string, endDate?: string): Promise<void> => {
  const params: Record<string, string> = {};
  if (startDate) params.start_date = startDate;
  if (endDate) params.end_date = endDate;
  
  const response = await apiClient.get(`/reports/${reportType}/pdf`, {
    params,
    responseType: 'blob',
  });
  
  const blob = new Blob([response.data], { type: 'application/pdf' });
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  
  // Format dates for filename if available
  let dateSuffix = '';
  if (startDate && endDate) {
    dateSuffix = `_${startDate}_to_${endDate}`;
  }
  
  link.setAttribute('download', `Report_${reportType}${dateSuffix}.pdf`);
  document.body.appendChild(link);
  link.click();
  link.parentNode?.removeChild(link);
  window.URL.revokeObjectURL(url);
};

// Frontend CSV Export utility - requires zero backend involvement
export const exportReportCsv = (reportType: ReportType, data: any[], keys: string[], headers: string[], startDate?: string, endDate?: string) => {
  if (!data || data.length === 0) {
    alert("No data available to export");
    return;
  }
  
  // Generate CSV content
  const headerRow = headers.map(h => `"${h}"`).join(',');
  const rows = data.map(row => {
    return keys.map(k => {
      let val = row[k];
      if (val === null || val === undefined) val = '';
      // Escape quotes
      val = String(val).replace(/"/g, '""');
      return `"${val}"`;
    }).join(',');
  });
  
  const csvContent = [headerRow, ...rows].join('\\n');
  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
  
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  
  // Format dates for filename if available
  let dateSuffix = '';
  if (startDate && endDate) {
    dateSuffix = `_${startDate}_to_${endDate}`;
  }
  
  link.setAttribute('download', `Report_${reportType}${dateSuffix}.csv`);
  document.body.appendChild(link);
  link.click();
  link.parentNode?.removeChild(link);
  window.URL.revokeObjectURL(url);
};
