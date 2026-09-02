import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, FileOutput, Copy, FileCheck2, Trash2, Edit, Printer } from 'lucide-react';
import { getQuotation, convertQuotationToInvoice, getQuotationPdf, deleteQuotation, duplicateQuotation } from '@/api/quotations';
import { useCompanyStore } from '@/stores/companyStore';
import { Button } from '@/components/ui/button';
import { QuotationStatus } from '@/types/quotation';
import { formatCurrency } from '@/lib/utils';

export default function QuotationDetailsPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { activeCompany } = useCompanyStore();

  const { data: quotation, isLoading, error } = useQuery({
    queryKey: ['quotation', id],
    queryFn: () => getQuotation(id as string),
    enabled: !!id,
  });

  const convertMutation = useMutation({
    mutationFn: convertQuotationToInvoice,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['quotation', id] });
      queryClient.invalidateQueries({ queryKey: ['quotations', activeCompany?.id] });
      // In a real app we'd navigate to the invoice here
      navigate('/app/quotations');
    },
  });

  const deleteMutation = useMutation({
    mutationFn: deleteQuotation,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['quotations', activeCompany?.id] });
      navigate('/app/quotations');
    },
  });

  const duplicateMutation = useMutation({
    mutationFn: duplicateQuotation,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['quotations', activeCompany?.id] });
      navigate(`/app/quotations/${data.id}`);
    },
  });

  if (isLoading) return <div className="p-8 text-center text-gray-500">Loading quotation...</div>;
  if (error || !quotation) return <div className="p-8 text-center text-red-500">Failed to load quotation.</div>;

  const handleExportPDF = async () => {
    try {
      const blob = await getQuotationPdf(quotation.id);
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
      const blob = await getQuotationPdf(quotation.id);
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



  const getStatusBadge = (status: QuotationStatus) => {
    switch (status) {
      case QuotationStatus.DRAFT: return <span className="bg-gray-100 text-gray-800 px-3 py-1 rounded-full text-sm font-semibold">DRAFT</span>;
      case QuotationStatus.CONVERTED_TO_INVOICE: return <span className="bg-purple-100 text-purple-800 px-3 py-1 rounded-full text-sm font-semibold">CONVERTED</span>;
      default: return <span className="bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-sm font-semibold uppercase">{status.replace('_', ' ')}</span>;
    }
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <Button variant="outline" size="icon" onClick={() => navigate('/app/quotations')}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-gray-900 flex items-center gap-3">
              {quotation.document_number}
              {getStatusBadge(quotation.status)}
            </h1>
            <p className="text-sm text-gray-500 mt-1">
              {new Date(quotation.document_date).toLocaleDateString()}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2 print-hidden flex-wrap justify-end">
          <Button variant="outline" onClick={handlePrint}>
            <Printer className="h-4 w-4 mr-2" />
            Print
          </Button>
          <Button variant="outline" onClick={handleExportPDF}>
            <FileOutput className="h-4 w-4 mr-2" />
            Export PDF
          </Button>
          {quotation.status !== QuotationStatus.CONVERTED_TO_INVOICE && (
            <Button variant="outline" onClick={() => navigate(`/app/quotations/${quotation.id}/edit`)}>
              <Edit className="h-4 w-4 mr-2" />
              Edit
            </Button>
          )}
          <Button variant="outline" onClick={() => duplicateMutation.mutate(quotation.id)}>
            <Copy className="h-4 w-4 mr-2" />
            Duplicate
          </Button>
          {quotation.status !== QuotationStatus.CONVERTED_TO_INVOICE && (
            <Button onClick={() => convertMutation.mutate(quotation.id)} className="bg-purple-600 hover:bg-purple-700 text-white">
              <FileCheck2 className="h-4 w-4 mr-2" />
              Convert to Invoice
            </Button>
          )}
          {quotation.status === QuotationStatus.DRAFT && (
            <Button variant="outline" className="text-red-600 hover:text-red-700 hover:bg-red-50" onClick={() => {
              if (window.confirm('Are you sure you want to delete this quotation?')) {
                deleteMutation.mutate(quotation.id);
              }
            }}>
              <Trash2 className="h-4 w-4 mr-2" />
              Delete
            </Button>
          )}
        </div>
      </div>

      {/* Content */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 print-content">
        {/* Main Details */}
        <div className="md:col-span-2 space-y-6">
          {/* Customer Info */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Customer Details</h2>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-sm text-gray-500">Name</p>
                <p className="font-medium">{quotation.customer?.name}</p>
              </div>
              <div>
                <p className="text-sm text-gray-500">Valid Until</p>
                <p className="font-medium">{quotation.valid_until ? new Date(quotation.valid_until).toLocaleDateString() : '-'}</p>
              </div>
            </div>
          </div>

          {/* Rooms and Items */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-0 overflow-hidden">
            <div className="p-6 border-b border-gray-200">
              <h2 className="text-lg font-semibold text-gray-900">Line Items</h2>
            </div>
            {quotation.rooms?.map((room) => (
              <div key={room.id} className="border-b border-gray-100 last:border-0">
                <div className="bg-gray-50 px-6 py-3 border-b border-gray-200 flex justify-between items-center">
                  <span className="font-medium text-gray-800">{room.name}</span>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm text-left">
                    <thead className="text-xs text-gray-500 uppercase bg-white">
                      <tr>
                        <th className="px-6 py-3 font-medium">Description</th>
                        <th className="px-6 py-3 font-medium text-right">Qty</th>
                        <th className="px-6 py-3 font-medium">Unit</th>
                        <th className="px-6 py-3 font-medium text-right">Price</th>
                        <th className="px-6 py-3 font-medium text-right">Tax %</th>
                        <th className="px-6 py-3 font-medium text-right">Total</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {room.line_items.map((item) => (
                        <tr key={item.id} className="hover:bg-gray-50/50">
                          <td className="px-6 py-4 font-medium text-gray-900">{item.description}</td>
                          <td className="px-6 py-4 text-right text-gray-600">{item.quantity}</td>
                          <td className="px-6 py-4 text-gray-500">{item.unit}</td>
                          <td className="px-6 py-4 text-right text-gray-600">{formatCurrency(item.unit_price)}</td>
                          <td className="px-6 py-4 text-right text-gray-500">{item.tax_rate}%</td>
                          <td className="px-6 py-4 text-right font-medium text-gray-900">{formatCurrency(item.total)}</td>
                        </tr>
                      ))}
                      {room.line_items.length === 0 && (
                        <tr>
                          <td colSpan={6} className="px-6 py-4 text-center text-gray-500">No items in this room</td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            ))}
          </div>

          {/* Notes */}
          {(quotation.notes || quotation.terms_and_conditions) && (
            <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 space-y-4">
              {quotation.notes && (
                <div>
                  <h3 className="text-sm font-semibold text-gray-900">Notes</h3>
                  <p className="mt-1 text-sm text-gray-600 whitespace-pre-wrap">{quotation.notes}</p>
                </div>
              )}
              {quotation.terms_and_conditions && (
                <div>
                  <h3 className="text-sm font-semibold text-gray-900">Terms & Conditions</h3>
                  <p className="mt-1 text-sm text-gray-600 whitespace-pre-wrap">{quotation.terms_and_conditions}</p>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Sidebar (Totals) */}
        <div className="space-y-6">
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Summary</h2>
            <div className="space-y-3 text-sm">
              <div className="flex justify-between text-gray-600">
                <span>Subtotal</span>
                <span>{formatCurrency(quotation.subtotal)}</span>
              </div>
              <div className="flex justify-between text-gray-600">
                <span>Tax</span>
                <span>{formatCurrency(quotation.tax_total)}</span>
              </div>
              {quotation.discount > 0 && (
                <div className="flex justify-between text-green-600">
                  <span>Discount</span>
                  <span>-{formatCurrency(quotation.discount)}</span>
                </div>
              )}
              <div className="pt-3 border-t border-gray-200 flex justify-between font-bold text-gray-900 text-lg">
                <span>Total</span>
                <span>{formatCurrency(quotation.grand_total)}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
