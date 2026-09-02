import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { format, subMonths } from 'date-fns';
import { Search, Calendar as CalendarIcon, FileSpreadsheet, Download } from 'lucide-react';

import { getReportData, exportReportCsv, getReportPdf } from '@/api/reports';
import type { ReportType } from '@/api/reports';
import { ReportTable } from '@/components/reports/ReportTable';
import { Button } from '@/components/ui/button';

import { formatCurrency } from '@/lib/utils';

const TaxSummaryView = ({ data, isLoading }: { data: any, isLoading: boolean }) => {
  if (isLoading) return <div className="p-8 text-center text-slate-500">Loading tax summary...</div>;
  if (!data || !data.sales) return <div className="p-8 text-center text-slate-500">No tax summary data available</div>;

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-6 overflow-y-auto pr-2 pb-4">
      {/* Sales Section */}
      <div className="bg-slate-50 rounded-lg p-5 border border-slate-200">
        <h3 className="font-semibold text-slate-800 mb-4 text-base border-b pb-2">Sales Tax</h3>
        <div className="space-y-3 text-sm">
          <div className="flex justify-between"><span className="text-slate-500">Taxable Value</span><span className="font-medium text-slate-900">{formatCurrency(data.sales.taxable)}</span></div>
          <div className="flex justify-between"><span className="text-slate-500">CGST</span><span className="font-medium text-slate-700">{formatCurrency(data.sales.cgst)}</span></div>
          <div className="flex justify-between"><span className="text-slate-500">SGST</span><span className="font-medium text-slate-700">{formatCurrency(data.sales.sgst)}</span></div>
          <div className="flex justify-between"><span className="text-slate-500">IGST</span><span className="font-medium text-slate-700">{formatCurrency(data.sales.igst)}</span></div>
          <div className="flex justify-between pt-2 border-t font-semibold"><span className="text-slate-800">Total Tax Collected</span><span className="text-indigo-600">{formatCurrency(data.sales.tax)}</span></div>
        </div>
      </div>
      
      {/* Purchases Section */}
      <div className="bg-slate-50 rounded-lg p-5 border border-slate-200">
        <h3 className="font-semibold text-slate-800 mb-4 text-base border-b pb-2">Input Tax Credit (ITC)</h3>
        <div className="space-y-3 text-sm">
          <div className="flex justify-between"><span className="text-slate-500">Taxable Value</span><span className="font-medium text-slate-900">{formatCurrency(data.purchases.taxable)}</span></div>
          <div className="flex justify-between pt-2 border-t font-semibold"><span className="text-slate-800">Total Tax Paid</span><span className="text-teal-600">{formatCurrency(data.purchases.tax)}</span></div>
        </div>
      </div>
      
      {/* Overall Section */}
      <div className="bg-white rounded-lg p-5 shadow-sm border border-slate-200">
        <h3 className="font-semibold text-slate-900 mb-4 text-base border-b pb-2">Net Tax Liability</h3>
        <div className="space-y-4 text-sm">
          <div className="flex justify-between"><span className="text-slate-500">Total Output Tax</span><span className="font-medium">{formatCurrency(data.overall.total_tax)}</span></div>
          <div className="flex justify-between text-teal-700"><span className="text-slate-500">Less: Input Tax Credit</span><span className="font-medium">-{formatCurrency(data.purchases.tax)}</span></div>
          <div className="flex justify-between pt-3 border-t text-base font-bold text-slate-900">
            <span>Net Tax Payable</span>
            <span className={data.overall.net_tax_liability >= 0 ? "text-red-600" : "text-green-600"}>
              {formatCurrency(data.overall.net_tax_liability)}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};

// Report Schemas
const REPORT_CONFIGS: Record<ReportType, { title: string, columns: any[], keys: string[], headers: string[] }> = {
  sales: {
    title: 'Sales Register',
    keys: ['invoice_number', 'invoice_date', 'customer_name', 'gstin', 'subtotal', 'cgst_amount', 'sgst_amount', 'igst_amount', 'grand_total', 'status'],
    headers: ['Invoice No', 'Date', 'Customer', 'GSTIN', 'Taxable', 'CGST', 'SGST', 'IGST', 'Total', 'Status'],
    columns: [
      { key: 'invoice_number', header: 'Invoice No' },
      { key: 'invoice_date', header: 'Date' },
      { key: 'customer_name', header: 'Customer' },
      { key: 'gstin', header: 'GSTIN' },
      { key: 'subtotal', header: 'Taxable', align: 'right', formatter: formatCurrency },
      { key: 'cgst_amount', header: 'CGST', align: 'right', formatter: formatCurrency },
      { key: 'sgst_amount', header: 'SGST', align: 'right', formatter: formatCurrency },
      { key: 'igst_amount', header: 'IGST', align: 'right', formatter: formatCurrency },
      { key: 'grand_total', header: 'Total', align: 'right', formatter: formatCurrency },
      { key: 'status', header: 'Status' }
    ]
  },
  purchases: {
    title: 'Purchase Register',
    keys: ['bill_number', 'bill_date', 'vendor_name', 'gstin', 'taxable_amount', 'tax_amount', 'total_amount', 'status'],
    headers: ['Bill No', 'Date', 'Vendor', 'GSTIN', 'Taxable', 'GST Amt', 'Total', 'Status'],
    columns: [
      { key: 'bill_number', header: 'Bill No' },
      { key: 'bill_date', header: 'Date' },
      { key: 'vendor_name', header: 'Vendor' },
      { key: 'gstin', header: 'GSTIN' },
      { key: 'taxable_amount', header: 'Taxable', align: 'right', formatter: formatCurrency },
      { key: 'tax_amount', header: 'GST Amt', align: 'right', formatter: formatCurrency },
      { key: 'total_amount', header: 'Total', align: 'right', formatter: formatCurrency },
      { key: 'status', header: 'Status' }
    ]
  },
  returns: {
    title: 'Returns Report',
    keys: ['invoice_number', 'invoice_date', 'party_name', 'gstin', 'subtotal', 'cgst_amount', 'sgst_amount', 'igst_amount', 'grand_total', 'type'],
    headers: ['Document No', 'Date', 'Party Name', 'GSTIN', 'Taxable', 'CGST', 'SGST', 'IGST', 'Total', 'Type'],
    columns: [
      { key: 'invoice_number', header: 'Doc No' },
      { key: 'invoice_date', header: 'Date' },
      { key: 'party_name', header: 'Party Name' },
      { key: 'gstin', header: 'GSTIN' },
      { key: 'subtotal', header: 'Taxable', align: 'right', formatter: formatCurrency },
      { key: 'cgst_amount', header: 'CGST', align: 'right', formatter: formatCurrency },
      { key: 'sgst_amount', header: 'SGST', align: 'right', formatter: formatCurrency },
      { key: 'igst_amount', header: 'IGST', align: 'right', formatter: formatCurrency },
      { key: 'grand_total', header: 'Total', align: 'right', formatter: formatCurrency },
      { key: 'type', header: 'Type' }
    ]
  },
  stock: {
    title: 'Stock Report',
    keys: ['product_name', 'sku', 'uom', 'quantity_on_hand', 'reorder_level', 'status', 'value'],
    headers: ['Product', 'SKU', 'UOM', 'Stock', 'Reorder', 'Status', 'Value'],
    columns: [
      { key: 'product_name', header: 'Product' },
      { key: 'sku', header: 'SKU' },
      { key: 'uom', header: 'UOM' },
      { key: 'quantity_on_hand', header: 'Stock', align: 'right' },
      { key: 'reorder_level', header: 'Reorder', align: 'right' },
      { key: 'status', header: 'Status' },
      { key: 'value', header: 'Value', align: 'right', formatter: formatCurrency }
    ]
  },
  payments: {
    title: 'Payment Summary',
    keys: ['date', 'document_number', 'party_name', 'type', 'method', 'amount', 'reference'],
    headers: ['Date', 'Document', 'Party Name', 'Type', 'Method', 'Amount', 'Reference'],
    columns: [
      { key: 'date', header: 'Date' },
      { key: 'document_number', header: 'Document' },
      { key: 'party_name', header: 'Party Name' },
      { key: 'type', header: 'Type' },
      { key: 'method', header: 'Method' },
      { key: 'amount', header: 'Amount', align: 'right', formatter: formatCurrency },
      { key: 'reference', header: 'Reference' }
    ]
  },
  gst: {
    title: 'GST Report',
    keys: ['date', 'document_number', 'party_name', 'gstin', 'taxable_value', 'cgst', 'sgst', 'igst', 'total_gst', 'type'],
    headers: ['Date', 'Document', 'Party Name', 'GSTIN', 'Taxable', 'CGST', 'SGST', 'IGST', 'Total GST', 'Type'],
    columns: [
      { key: 'date', header: 'Date' },
      { key: 'document_number', header: 'Document' },
      { key: 'party_name', header: 'Party Name' },
      { key: 'gstin', header: 'GSTIN' },
      { key: 'taxable_value', header: 'Taxable', align: 'right', formatter: formatCurrency },
      { key: 'cgst', header: 'CGST', align: 'right', formatter: formatCurrency },
      { key: 'sgst', header: 'SGST', align: 'right', formatter: formatCurrency },
      { key: 'igst', header: 'IGST', align: 'right', formatter: formatCurrency },
      { key: 'total_gst', header: 'Total GST', align: 'right', formatter: formatCurrency },
      { key: 'type', header: 'Type' }
    ]
  },
  'tax-summary': {
    title: 'Tax Summary',
    keys: ['metric', 'amount'],
    headers: ['Metric', 'Amount'],
    columns: [
      { key: 'metric', header: 'Metric' },
      { key: 'amount', header: 'Amount', align: 'right', formatter: formatCurrency }
    ]
  }
};

export default function ReportsDashboard() {
  const [activeTab, setActiveTab] = useState<ReportType>('sales');
  
  // Default date range (last 1 month)
  const today = new Date();
  const defaultStart = format(subMonths(today, 1), 'yyyy-MM-dd');
  const defaultEnd = format(today, 'yyyy-MM-dd');
  
  const [startDate, setStartDate] = useState(defaultStart);
  const [endDate, setEndDate] = useState(defaultEnd);
  
  // Date params are only used if the report type isn't 'stock' (which is real-time)
  const dateParams = activeTab !== 'stock' ? { startDate, endDate } : undefined;

  const { data = [], isLoading, isFetching, refetch } = useQuery({
    queryKey: ['reports', activeTab, dateParams?.startDate, dateParams?.endDate],
    queryFn: () => getReportData(activeTab, dateParams?.startDate, dateParams?.endDate),
    staleTime: 60000,
  });

  const config = REPORT_CONFIGS[activeTab];

  const handleExportCSV = () => {
    exportReportCsv(activeTab, data, config.keys, config.headers, dateParams?.startDate, dateParams?.endDate);
  };

  const handleExportPDF = async () => {
    try {
      await getReportPdf(activeTab, dateParams?.startDate, dateParams?.endDate);
    } catch (error) {
      console.error("Failed to export PDF:", error);
      alert("Failed to export PDF");
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Reports</h1>
          <p className="text-gray-500 mt-1">Generate and export professional business reports</p>
        </div>
        <div className="mt-4 sm:mt-0 flex gap-2 flex-wrap">
          <Button onClick={handleExportPDF} disabled={activeTab !== 'tax-summary' && data.length === 0} className="flex items-center gap-2">
            <Download className="w-4 h-4" /> Export PDF
          </Button>
          <Button variant="outline" onClick={handleExportCSV} disabled={activeTab !== 'tax-summary' && data.length === 0} className="flex items-center gap-2">
            <FileSpreadsheet className="w-4 h-4" /> Export CSV
          </Button>
        </div>
      </div>

      <div className="bg-white p-4 rounded-xl shadow-sm border border-gray-100 flex flex-col md:flex-row gap-6">
        {/* Sidebar Tabs */}
        <div className="w-full md:w-48 lg:w-56 flex-shrink-0 flex flex-col space-y-1">
          {Object.entries(REPORT_CONFIGS).map(([key, cfg]) => {
            const isActive = activeTab === key;
            return (
              <button
                key={key}
                onClick={() => setActiveTab(key as ReportType)}
                className={`text-left px-4 py-2.5 rounded-md text-sm font-medium transition-colors ${
                  isActive 
                    ? 'bg-indigo-50 text-indigo-700' 
                    : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
                }`}
              >
                {cfg.title}
              </button>
            );
          })}
        </div>

        {/* Content Area */}
        <div id="reports-content-area" className="flex-1 flex flex-col min-w-0 print-content">
          
          {/* Filters Bar */}
          <div className="flex flex-wrap items-end gap-4 mb-4 pb-4 border-b border-gray-100 print-hidden">
            {activeTab !== 'stock' && (
              <>
                <div className="flex flex-col">
                  <label className="text-xs text-gray-500 mb-1">Start Date</label>
                  <div className="relative">
                    <CalendarIcon className="w-4 h-4 absolute left-3 top-2.5 text-gray-400" />
                    <input 
                      type="date" 
                      value={startDate}
                      onChange={(e) => setStartDate(e.target.value)}
                      className="pl-9 pr-3 py-2 border border-gray-300 rounded-md text-sm focus:ring-indigo-500 focus:border-indigo-500"
                    />
                  </div>
                </div>
                <div className="flex flex-col">
                  <label className="text-xs text-gray-500 mb-1">End Date</label>
                  <div className="relative">
                    <CalendarIcon className="w-4 h-4 absolute left-3 top-2.5 text-gray-400" />
                    <input 
                      type="date" 
                      value={endDate}
                      onChange={(e) => setEndDate(e.target.value)}
                      className="pl-9 pr-3 py-2 border border-gray-300 rounded-md text-sm focus:ring-indigo-500 focus:border-indigo-500"
                    />
                  </div>
                </div>
                <Button variant="outline" onClick={() => refetch()} className="flex items-center gap-2">
                  <Search className="w-4 h-4" /> Filter
                </Button>
              </>
            )}
            {activeTab === 'stock' && (
              <div className="text-sm text-gray-500 py-2">
                Showing real-time stock balances across all warehouses.
              </div>
            )}
          </div>

          {/* Table or Custom View */}
          <div className="flex-1 overflow-hidden flex flex-col min-h-0">
            <h2 className="text-lg font-semibold mb-3 flex-shrink-0">{config.title}</h2>
            <div className="flex-1 overflow-hidden">
              {activeTab === 'tax-summary' ? (
                <TaxSummaryView data={data} isLoading={isLoading || isFetching} />
              ) : (
                <ReportTable 
                  columns={config.columns} 
                  data={data} 
                  isLoading={isLoading || isFetching} 
                />
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
