import { useState, useEffect } from 'react';
import { X, Printer } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { apiClient } from '@/api/client';
import { formatCurrency } from '@/lib/utils';

interface ReportPreviewDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  reportType: string;
  startDate?: string;
  endDate?: string;
}

export function ReportPreviewDialog({ open, onOpenChange, reportType, startDate, endDate }: ReportPreviewDialogProps) {
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (open) {
      fetchPreview();
    }
  }, [open, reportType, startDate, endDate]);

  const fetchPreview = async () => {
    setLoading(true);
    setError(null);
    try {
      const dbTypeMap: Record<string, string> = {
        'sales': 'sales_register',
        'purchases': 'purchase_register',
        'returns': 'sales_return', // simplified for demo
        'stock': 'stock_report',
        'payments': 'payment_summary',
        'gst': 'gst_report',
        'tax-summary': 'tax_summary'
      };
      const apiType = dbTypeMap[reportType] || reportType;
      
      const sDate = startDate || new Date().toISOString().split('T')[0];
      const eDate = endDate || new Date().toISOString().split('T')[0];
      
      const response = await apiClient.get('/report-export/preview', {
        params: {
          report_type: apiType,
          start_date: sDate,
          end_date: eDate
        }
      });
      setData(response.data);
    } catch (err: any) {
      console.error('Preview error:', err);
      setError('Failed to load report preview.');
    } finally {
      setLoading(false);
    }
  };

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="bg-white rounded-lg shadow-xl w-full max-w-5xl max-h-[90vh] flex flex-col overflow-hidden">
        
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b">
          <h2 className="text-lg font-semibold">Report Preview</h2>
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={() => window.print()} className="flex items-center gap-2">
              <Printer className="w-4 h-4" /> Print
            </Button>
            <Button variant="ghost" size="icon" onClick={() => onOpenChange(false)}>
              <X className="w-5 h-5" />
            </Button>
          </div>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-auto p-8 bg-gray-50 print:bg-white print:p-0">
          {loading ? (
            <div className="flex items-center justify-center h-full">Loading preview...</div>
          ) : error ? (
            <div className="text-red-500 text-center">{error}</div>
          ) : data ? (
            <div className="max-w-4xl mx-auto bg-white p-8 border rounded-lg shadow-sm print:shadow-none print:border-none">
              
              {/* Document Header - No App Name */}
              <div className="text-center mb-8">
                <h1 className="text-2xl font-bold mb-6">{data.company_name}</h1>
                
                <h2 className="text-xl font-semibold uppercase">{data.report_type}</h2>
                <p className="text-sm text-gray-500 mt-1">Period: {data.period_from} to {data.period_to}</p>
              </div>

              {/* Data Table */}
              {data.is_product_level && data.bills && data.bills.length > 0 && (
                <div className="space-y-8">
                  {data.bills.map((bill: any, idx: number) => (
                    <div key={idx} className="mb-6 page-break-inside-avoid">
                      <div className="bg-gray-100 p-2 font-medium text-sm flex justify-between rounded-t-md">
                        <span>Bill No: {bill.bill_number} | Date: {bill.bill_date}</span>
                        <span>{bill.party_label}: {bill.party_name}</span>
                      </div>
                      <table className="w-full text-sm border-x border-b border-gray-200">
                        <thead className="bg-gray-50 text-gray-700">
                          <tr>
                            <th className="p-2 text-left border-b font-medium">Product</th>
                            <th className="p-2 text-right border-b font-medium">Qty</th>
                            <th className="p-2 text-right border-b font-medium">Rate</th>
                            <th className="p-2 text-right border-b font-medium">Tax</th>
                            <th className="p-2 text-right border-b font-medium">Total</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-100">
                          {bill.items.map((item: any, iIdx: number) => (
                            <tr key={iIdx}>
                              <td className="p-2 text-left">{item.product}</td>
                              <td className="p-2 text-right">{item.qty} {item.uom}</td>
                              <td className="p-2 text-right">{formatCurrency(item.rate)}</td>
                              <td className="p-2 text-right">{formatCurrency(item.tax)}</td>
                              <td className="p-2 text-right font-medium">{formatCurrency(item.total)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  ))}
                </div>
              )}
              
              {data.is_product_level && data.tax_summary && data.tax_summary.length > 0 && (
                <div className="mt-8 page-break-inside-avoid">
                  <h3 className="text-lg font-semibold mb-4">Tax Summary</h3>
                  <table className="w-1/2 min-w-[300px] text-sm border-x border-t border-b border-gray-200">
                    <thead className="bg-gray-50 text-gray-700">
                      <tr>
                        <th className="p-2 text-left border-b font-medium">Tax Rate (%)</th>
                        <th className="p-2 text-right border-b font-medium">Taxable Amount</th>
                        <th className="p-2 text-right border-b font-medium">Total Tax</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {data.tax_summary.map((tax: any, idx: number) => (
                        <tr key={idx}>
                          <td className="p-2 text-left">{tax.tax_rate}%</td>
                          <td className="p-2 text-right">{formatCurrency(tax.taxable_amount)}</td>
                          <td className="p-2 text-right font-medium">{formatCurrency(tax.total_tax)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {!data.is_product_level && data.summary_rows && data.summary_rows.length > 0 && (
                <table className="w-full text-sm border border-gray-200">
                  <thead className="bg-gray-100 text-gray-700">
                    <tr>
                      {data.summary_headers?.map((h: string, i: number) => (
                        <th key={i} className="p-2 text-left border-b font-medium">{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {data.summary_rows.map((row: any, rIdx: number) => {
                      let cells: React.ReactNode[] = [];
                      if (data.report_type.toLowerCase().includes("gst")) {
                        cells = [row.date, row.transaction_no, row.party_name, row.extra?.type, formatCurrency(row.amount), formatCurrency(row.tax_amount), formatCurrency(row.extra?.cgst), formatCurrency(row.extra?.sgst), formatCurrency(row.extra?.igst), formatCurrency(row.tax_amount)];
                      } else if (data.report_type.toLowerCase().includes("payment")) {
                        cells = [row.date, row.party_name, row.transaction_no, row.description, row.extra?.method, row.extra?.reference, formatCurrency(row.amount)];
                      } else if (data.report_type.toLowerCase().includes("stock")) {
                        cells = [row.description, row.extra?.sku, row.extra?.uom, row.extra?.quantity_on_hand, row.extra?.reorder_level, row.extra?.status, formatCurrency(row.extra?.value)];
                      }
                      
                      return (
                        <tr key={rIdx}>
                          {cells.map((c, i) => (
                            <td key={i} className="p-2 text-left text-gray-600">{c}</td>
                          ))}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              )}
              
              {(!data.bills || data.bills.length === 0) && (!data.summary_rows || data.summary_rows.length === 0) && (
                <div className="text-center text-gray-500 py-12 border rounded-md">
                  No data found for the selected period.
                </div>
              )}

            </div>
          ) : null}
        </div>
      </div>
      
      <style>{`
        @media print {
          body * {
            visibility: hidden;
          }
          .fixed.inset-0, .fixed.inset-0 * {
            visibility: visible;
          }
          .fixed.inset-0 {
            position: absolute;
            left: 0;
            top: 0;
            width: 100%;
            padding: 0;
            background: white;
          }
          .fixed > div {
            box-shadow: none;
            max-width: none;
          }
          .print\\:hidden, .p-4.border-b {
            display: none !important;
          }
          .page-break-inside-avoid {
            page-break-inside: avoid;
          }
        }
      `}</style>
    </div>
  );
}
