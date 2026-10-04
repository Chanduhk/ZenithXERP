import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, Edit, Printer, Download, Share2 } from 'lucide-react';
import { getInvoice, downloadPdf, getPdfBlob } from '@/api/invoices';
import { Button } from '@/components/ui/button';
import { InvoiceStatus } from '@/types/invoice';
import { DocumentPreview, mapInvoiceToDocument } from '@/components/documents/DocumentPreview';
import { formatDate } from '@/utils/dateUtils';

export default function InvoiceDetailsPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [isExporting, setIsExporting] = useState(false);

  const handleExportPDF = async () => {
    try {
      setIsExporting(true);
      await downloadPdf(id as string, `Invoice.pdf`);
    } catch (err) {
      console.error(err);
      alert('Failed to export PDF');
    } finally {
      setIsExporting(false);
    }
  };

  const handlePrint = async () => {
    try {
      setIsExporting(true);
      const blob = await getPdfBlob(id as string);
      const blobUrl = URL.createObjectURL(blob);
      
      const iframe = document.createElement('iframe');
      iframe.style.display = 'none';
      iframe.src = blobUrl;
      
      iframe.onload = () => {
        setTimeout(() => {
          iframe.contentWindow?.print();
          // Cleanup after print dialog opens
          setTimeout(() => {
            document.body.removeChild(iframe);
            URL.revokeObjectURL(blobUrl);
          }, 60000); // 1 minute to ensure printing isn't interrupted
        }, 200);
      };
      
      document.body.appendChild(iframe);
    } catch (err) {
      console.error('Print failed:', err);
      alert('Failed to print document.');
    } finally {
      setIsExporting(false);
    }
  };

  const handleShare = async () => {
    alert('Coming Soon');
  };

  const { data: invoice, isLoading, error } = useQuery({
    queryKey: ['invoice', id],
    queryFn: () => getInvoice(id as string),
    enabled: !!id,
  });

  if (isLoading) return <div className="p-8 text-center text-slate-500 dark:text-slate-400">Loading invoice...</div>;
  if (error || !invoice) return <div className="p-8 text-center text-red-500">Failed to load invoice.</div>;
  const getStatusBadge = (status: InvoiceStatus) => {
    switch (status) {
      case InvoiceStatus.DRAFT: return <span className="bg-slate-100 text-slate-800 dark:text-slate-200 px-3 py-1 rounded-full text-sm font-semibold">DRAFT</span>;
      case InvoiceStatus.PAID: return <span className="bg-green-100 text-green-800 px-3 py-1 rounded-full text-sm font-semibold">PAID</span>;
      case InvoiceStatus.PARTIALLY_PAID: return <span className="bg-yellow-100 text-yellow-800 px-3 py-1 rounded-full text-sm font-semibold">PARTIAL</span>;
      case InvoiceStatus.OVERDUE: return <span className="bg-red-100 text-red-800 px-3 py-1 rounded-full text-sm font-semibold">OVERDUE</span>;
      case InvoiceStatus.SENT: return <span className="bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-sm font-semibold">SENT</span>;
      case InvoiceStatus.CANCELLED: return <span className="bg-slate-100 text-slate-800 dark:text-slate-200 px-3 py-1 rounded-full text-sm font-semibold">CANCELLED</span>;
      case InvoiceStatus.POSTED: return <span className="bg-purple-100 text-purple-800 px-3 py-1 rounded-full text-sm font-semibold">POSTED</span>;
      default: return <span className="bg-slate-100 text-slate-800 dark:text-slate-200 px-3 py-1 rounded-full text-sm font-semibold">{String(status).toUpperCase()}</span>;
    }
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 print-hidden">
        <div className="flex items-center gap-4">
          <Button variant="outline" size="icon" onClick={() => navigate('/app/invoices')}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white flex items-center gap-3">
              {invoice.invoice_number}
              {getStatusBadge(invoice.status)}
            </h1>
            <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
              {formatDate(invoice.invoice_date)}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2 print-hidden">
          <Button variant="outline" onClick={handleExportPDF} disabled={isExporting}>
            <Download className="h-4 w-4 mr-2" />
            Export PDF
          </Button>
          <Button variant="outline" onClick={handlePrint} disabled={isExporting}>
            <Printer className="h-4 w-4 mr-2" />
            Print
          </Button>
          <Button variant="outline" onClick={handleShare} disabled={isExporting}>
            <Share2 className="h-4 w-4 mr-2" />
            Share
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
      <div className="print-content">
        <DocumentPreview data={mapInvoiceToDocument(invoice)} />
      </div>
    </div>
  );
}
