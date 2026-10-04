import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, Copy, FileCheck2, Trash2, Edit, Printer, Download, Share2 } from 'lucide-react';
import { getQuotation, convertQuotationToInvoice, deleteQuotation, duplicateQuotation, downloadPdf, getPdfBlob } from '@/api/quotations';
import { useCompanyStore } from '@/stores/companyStore';
import { Button } from '@/components/ui/button';
import { QuotationStatus } from '@/types/quotation';
import { DocumentPreview, mapQuotationToDocument } from '@/components/documents/DocumentPreview';
import { formatDate } from '@/utils/dateUtils';

export default function QuotationDetailsPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { activeCompany } = useCompanyStore();
  const [isExporting, setIsExporting] = useState(false);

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

  const handleExportPDF = async () => {
    try {
      setIsExporting(true);
      await downloadPdf(id as string, `Quotation.pdf`);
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

  if (isLoading) return <div className="p-8 text-center text-gray-500 dark:text-gray-400 dark:text-gray-500">Loading quotation...</div>;
  if (error || !quotation) return <div className="p-8 text-center text-red-500">Failed to load quotation.</div>;

  const getStatusBadge = (status: QuotationStatus) => {
    switch (status) {
      case QuotationStatus.DRAFT: return <span className="bg-gray-100 text-gray-800 dark:text-gray-200 px-3 py-1 rounded-full text-sm font-semibold">DRAFT</span>;
      case QuotationStatus.CONVERTED_TO_INVOICE: return <span className="bg-purple-100 text-purple-800 px-3 py-1 rounded-full text-sm font-semibold">CONVERTED</span>;
      default: return <span className="bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-sm font-semibold uppercase">{status.replace('_', ' ')}</span>;
    }
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 print-hidden">
        <div className="flex items-center gap-4">
          <Button variant="outline" size="icon" onClick={() => navigate('/app/quotations')}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-gray-900 dark:text-white flex items-center gap-3">
              {quotation.document_number}
              {getStatusBadge(quotation.status)}
            </h1>
            <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500 mt-1">
              {formatDate(quotation.document_date)}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2 print-hidden flex-wrap justify-end">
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
      <div className="print-content">
        <DocumentPreview data={mapQuotationToDocument(quotation)} />
      </div>
    </div>
  );
}
