import { useParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, FileOutput, Edit, Printer } from 'lucide-react';
import { getInvoice, getInvoicePdf } from '@/api/invoices';
import { Button } from '@/components/ui/button';
import { InvoiceStatus } from '@/types/invoice';

export default function InvoiceDetailsPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const { data: invoice, isLoading, error } = useQuery({
    queryKey: ['invoice', id],
    queryFn: () => getInvoice(id as string),
    enabled: !!id,
  });

  if (isLoading) return <div className="p-8 text-center text-slate-500">Loading invoice...</div>;
  if (error || !invoice) return <div className="p-8 text-center text-red-500">Failed to load invoice.</div>;

  const handleExportPDF = async () => {
    try {
      const blob = await getInvoicePdf(invoice.id);
      if (blob.type === 'application/json') {
        const text = await blob.text();
        const json = JSON.parse(text);
        throw new Error(json.detail || "Failed to generate PDF");
      }
      const url = window.URL.createObjectURL(blob);
      window.open(url, '_blank');
    } catch (error: any) {
      alert(error.message || "Failed to export PDF.");
    }
  };

  const handlePrint = async () => {
    try {
      const blob = await getInvoicePdf(invoice.id);
      if (blob.type === 'application/json') {
        const text = await blob.text();
        const json = JSON.parse(text);
        throw new Error(json.detail || "Failed to generate PDF");
      }
      const url = window.URL.createObjectURL(blob);
      const iframe = document.createElement('iframe');
      iframe.style.display = 'none';
      iframe.src = url;
      document.body.appendChild(iframe);
      iframe.onload = () => {
        iframe.contentWindow?.print();
      };
    } catch (error: any) {
      alert(error.message || "Failed to print PDF.");
    }
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR'
    }).format(amount);
  };

  const getStatusBadge = (status: InvoiceStatus) => {
    switch (status) {
      case InvoiceStatus.DRAFT: return <span className="bg-slate-100 text-slate-800 px-3 py-1 rounded-full text-sm font-semibold">DRAFT</span>;
      case InvoiceStatus.PAID: return <span className="bg-green-100 text-green-800 px-3 py-1 rounded-full text-sm font-semibold">PAID</span>;
      case InvoiceStatus.PARTIALLY_PAID: return <span className="bg-yellow-100 text-yellow-800 px-3 py-1 rounded-full text-sm font-semibold">PARTIAL</span>;
      case InvoiceStatus.OVERDUE: return <span className="bg-red-100 text-red-800 px-3 py-1 rounded-full text-sm font-semibold">OVERDUE</span>;
      case InvoiceStatus.SENT: return <span className="bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-sm font-semibold">SENT</span>;
      case InvoiceStatus.CANCELLED: return <span className="bg-slate-100 text-slate-800 px-3 py-1 rounded-full text-sm font-semibold">CANCELLED</span>;
      case InvoiceStatus.POSTED: return <span className="bg-purple-100 text-purple-800 px-3 py-1 rounded-full text-sm font-semibold">POSTED</span>;
      default: return <span className="bg-slate-100 text-slate-800 px-3 py-1 rounded-full text-sm font-semibold">{String(status).toUpperCase()}</span>;
    }
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <Button variant="outline" size="icon" onClick={() => navigate('/app/invoices')}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 flex items-center gap-3">
              {invoice.invoice_number}
              {getStatusBadge(invoice.status)}
            </h1>
            <p className="text-sm text-slate-500 mt-1">
              {new Date(invoice.invoice_date).toLocaleDateString()}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2 print-hidden">
          <Button variant="outline" onClick={handlePrint}>
            <Printer className="h-4 w-4 mr-2" />
            Print
          </Button>
          <Button variant="outline" onClick={handleExportPDF}>
            <FileOutput className="h-4 w-4 mr-2" />
            PDF
          </Button>
          {invoice.status === InvoiceStatus.DRAFT && (
            <Button variant="outline" onClick={() => navigate(`/app/invoices/${invoice.id}/edit`)}>
              <Edit className="h-4 w-4 mr-2" />
              Edit
            </Button>
          )}
        </div>
      </div>

      {/* Content */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 print-content">
        {/* Main Details */}
        <div className="md:col-span-2 space-y-6">
          {/* Customer Info */}
          <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-6">
            <h2 className="text-lg font-semibold text-slate-900 mb-4">Customer Details</h2>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-sm text-slate-500">Name</p>
                <p className="font-medium">{invoice.customer?.name}</p>
                {invoice.customer?.gstin && (
                  <p className="text-sm mt-1 text-slate-500">GSTIN: <span className="font-medium text-slate-900">{invoice.customer.gstin}</span></p>
                )}
              </div>
              <div>
                <p className="text-sm text-slate-500">Due Date</p>
                <p className="font-medium">{invoice.due_date ? new Date(invoice.due_date).toLocaleDateString() : '-'}</p>
              </div>
            </div>
          </div>

          {/* Line Items */}
          <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-0 overflow-hidden">
            <div className="p-6 border-b border-slate-200">
              <h2 className="text-lg font-semibold text-slate-900">Line Items</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-xs text-slate-500 uppercase bg-slate-50">
                  <tr>
                    <th className="px-6 py-3 font-medium">Description</th>
                    <th className="px-6 py-3 font-medium text-right">Qty</th>
                    <th className="px-6 py-3 font-medium">Unit</th>
                    <th className="px-6 py-3 font-medium text-right">Rate</th>
                    <th className="px-6 py-3 font-medium text-right">Tax %</th>
                    <th className="px-6 py-3 font-medium text-right">Total</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {invoice.items.map((item) => (
                    <tr key={item.id} className="hover:bg-slate-50/50">
                      <td className="px-6 py-4 font-medium text-slate-900">{item.description}</td>
                      <td className="px-6 py-4 text-right text-slate-600">{item.quantity}</td>
                      <td className="px-6 py-4 text-slate-500">{item.unit}</td>
                      <td className="px-6 py-4 text-right text-slate-600">{formatCurrency(item.rate)}</td>
                      <td className="px-6 py-4 text-right text-slate-500">{item.tax_rate}%</td>
                      <td className="px-6 py-4 text-right font-medium text-slate-900">{formatCurrency(item.total)}</td>
                    </tr>
                  ))}
                  {invoice.items.length === 0 && (
                    <tr>
                      <td colSpan={6} className="px-6 py-4 text-center text-slate-500">No items</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Notes */}
          {(invoice.notes || invoice.terms_and_conditions) && (
            <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-6 space-y-4">
              {invoice.notes && (
                <div>
                  <h3 className="text-sm font-semibold text-slate-900">Notes</h3>
                  <p className="mt-1 text-sm text-slate-600 whitespace-pre-wrap">{invoice.notes}</p>
                </div>
              )}
              {invoice.terms_and_conditions && (
                <div>
                  <h3 className="text-sm font-semibold text-slate-900">Terms & Conditions</h3>
                  <p className="mt-1 text-sm text-slate-600 whitespace-pre-wrap">{invoice.terms_and_conditions}</p>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Sidebar (Totals) */}
        <div className="space-y-6">
          <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-6">
            <h2 className="text-lg font-semibold text-slate-900 mb-4">Summary</h2>
            <div className="space-y-3 text-sm">
              <div className="flex justify-between text-slate-600">
                <span>Subtotal</span>
                <span>{formatCurrency(invoice.subtotal)}</span>
              </div>
              
              {invoice.discount_amount > 0 && (
                <div className="flex justify-between text-red-600">
                  <span>Discount</span>
                  <span>-{formatCurrency(invoice.discount_amount)}</span>
                </div>
              )}
              
              <div className="flex justify-between text-slate-600">
                <span>Taxable Amount</span>
                <span>{formatCurrency(invoice.subtotal - invoice.discount_amount)}</span>
              </div>
              
              {invoice.cgst_total > 0 && (
                <div className="flex justify-between text-slate-600">
                  <span>CGST</span>
                  <span>{formatCurrency(invoice.cgst_total)}</span>
                </div>
              )}
              {invoice.sgst_total > 0 && (
                <div className="flex justify-between text-slate-600">
                  <span>SGST</span>
                  <span>{formatCurrency(invoice.sgst_total)}</span>
                </div>
              )}
              {invoice.igst_total > 0 && (
                <div className="flex justify-between text-slate-600">
                  <span>IGST</span>
                  <span>{formatCurrency(invoice.igst_total)}</span>
                </div>
              )}
              
              <div className="flex justify-between text-slate-600">
                <span>Round Off</span>
                <span>{formatCurrency(invoice.round_off)}</span>
              </div>
              
              <div className="pt-3 mt-3 border-t border-slate-200 flex justify-between font-bold text-slate-900 text-lg">
                <span>Grand Total</span>
                <span>{formatCurrency(invoice.grand_total)}</span>
              </div>
              
              {invoice.amount_in_words && (
                <div className="text-xs text-slate-500 pt-1 capitalize text-right">
                  {invoice.amount_in_words}
                </div>
              )}
              
              {invoice.amount_paid > 0 && (
                <div className="pt-3 mt-3 border-t border-slate-200 flex justify-between text-green-600">
                  <span>Amount Paid</span>
                  <span>{formatCurrency(invoice.amount_paid)}</span>
                </div>
              )}
              
              {invoice.balance_due > 0 && (
                <div className="flex justify-between font-bold text-red-600 text-lg">
                  <span>Balance Due</span>
                  <span>{formatCurrency(invoice.balance_due)}</span>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
