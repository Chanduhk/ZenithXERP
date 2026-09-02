import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { FileText, Plus, Eye, Trash2, Copy, FileOutput, Edit } from 'lucide-react';
import { getQuotations, deleteQuotation, duplicateQuotation, getQuotationPdf, convertQuotationToInvoice } from '@/api/quotations';
import { useCompanyStore } from '@/stores/companyStore';
import { DataTable, type Column } from '@/components/master-data/DataTable';
import { ConfirmationDialog } from '@/components/master-data/ConfirmationDialog';
import { Button } from '@/components/ui/button';
import type { Quotation } from '@/types/quotation';
import { QuotationStatus } from '@/types/quotation';
import { formatCurrency } from '@/lib/utils';

export default function QuotationsPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { activeCompany } = useCompanyStore();
  
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false);
  const [quotationToDelete, setQuotationToDelete] = useState<Quotation | null>(null);

  // Debounce search
  React.useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(1);
    }, 500);
    return () => clearTimeout(timer);
  }, [search]);

  // Query
  const { data, isLoading, error } = useQuery({
    queryKey: ['quotations', activeCompany?.id, page, debouncedSearch],
    queryFn: () => getQuotations(debouncedSearch),
    enabled: !!activeCompany?.id,
  });

  // Mutations
  const deleteMutation = useMutation({
    mutationFn: deleteQuotation,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['quotations', activeCompany?.id] });
      setIsDeleteDialogOpen(false);
      setQuotationToDelete(null);
    },
  });

  const duplicateMutation = useMutation({
    mutationFn: duplicateQuotation,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['quotations', activeCompany?.id] });
      navigate(`/app/quotations/${data.id}`);
    },
  });

  const convertMutation = useMutation({
    mutationFn: convertQuotationToInvoice,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['quotations', activeCompany?.id] });
      navigate(`/app/invoices/${data.id}/edit`); // Take them to edit mode to review invoice
    },
    onError: (error: any) => {
      alert(error.response?.data?.detail || "Failed to convert quotation to invoice");
    }
  });

  // Handlers
  const handleCreate = () => {
    navigate('/app/quotations/new');
  };

  const handleView = (quotation: Quotation) => {
    navigate(`/app/quotations/${quotation.id}`);
  };

  const handleEdit = (quotation: Quotation) => {
    navigate(`/app/quotations/${quotation.id}/edit`);
  };

  const handleDelete = (quotation: Quotation) => {
    setQuotationToDelete(quotation);
    setIsDeleteDialogOpen(true);
  };

  const handleDuplicate = (quotation: Quotation) => {
    duplicateMutation.mutate(quotation.id);
  };

  const handleConvert = (quotation: Quotation) => {
    if (window.confirm(`Convert quotation ${quotation.document_number} to an invoice?`)) {
      convertMutation.mutate(quotation.id);
    }
  };

  const handleExportPDF = async (quotation: Quotation) => {
    try {
      const blob = await getQuotationPdf(quotation.id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `Quotation_${quotation.document_number}.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Failed to export PDF:', error);
    }
  };

  const getStatusColor = (status: QuotationStatus) => {
    switch (status) {
      case QuotationStatus.DRAFT: return 'bg-gray-100 text-gray-800';
      case QuotationStatus.SENT: return 'bg-blue-100 text-blue-800';
      case QuotationStatus.ACCEPTED: return 'bg-green-100 text-green-800';
      case QuotationStatus.REJECTED: return 'bg-red-100 text-red-800';
      case QuotationStatus.EXPIRED: return 'bg-orange-100 text-orange-800';
      case QuotationStatus.CONVERTED_TO_INVOICE: return 'bg-purple-100 text-purple-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };



  const columns: Column<Quotation>[] = [
    { key: 'document_number', header: 'Document No.', render: (q) => <span className="font-medium text-gray-900">{q.document_number}</span> },
    { key: 'customer', header: 'Customer', render: (q) => q.customer?.name || '-' },
    { key: 'document_date', header: 'Date', render: (q) => new Date(q.document_date).toLocaleDateString() },
    { key: 'grand_total', header: 'Total', render: (q) => formatCurrency(q.grand_total) },
    { 
      key: 'status', 
      header: 'Status', 
      render: (q) => (
        <span className={`px-2 py-1 inline-flex text-xs leading-5 font-semibold rounded-full uppercase ${getStatusColor(q.status)}`}>
          {q.status.replace('_', ' ')}
        </span>
      ) 
    },
  ];

  if (!activeCompany) {
    return <div className="p-8 text-center text-gray-500">Please select a company first.</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-gray-900 flex items-center gap-2">
            <FileText className="h-6 w-6 text-blue-600" />
            Quotations
          </h1>
          <p className="text-sm text-gray-500">
            Create and manage quotations and estimates
          </p>
        </div>
        <Button onClick={handleCreate} className="w-full sm:w-auto">
          <Plus className="h-4 w-4 mr-2" />
          Create Quotation
        </Button>
      </div>

      {error && (
        <div className="bg-red-50 text-red-600 p-4 rounded-md">
          Failed to load quotations. Please try again.
        </div>
      )}

      <DataTable
        data={data?.items || []}
        columns={columns}
        keyExtractor={(item) => item.id}
        isLoading={isLoading}
        search={search}
        onSearchChange={setSearch}
        page={page}
        totalPages={Math.ceil((data?.total || 0) / 10)}
        onPageChange={setPage}
        actions={(item) => (
          <div className="flex items-center justify-end gap-1">
            <Button variant="ghost" size="icon" onClick={() => handleView(item)} title="View">
              <Eye className="h-4 w-4 text-gray-500 hover:text-blue-600" />
            </Button>
            {item.status !== QuotationStatus.CONVERTED_TO_INVOICE && (
              <Button variant="ghost" size="icon" onClick={() => handleEdit(item)} title="Edit">
                <Edit className="h-4 w-4 text-gray-500 hover:text-orange-600" />
              </Button>
            )}
            <Button variant="ghost" size="icon" onClick={() => handleExportPDF(item)} title="Export PDF">
              <FileOutput className="h-4 w-4 text-gray-500 hover:text-green-600" />
            </Button>
            {item.status !== QuotationStatus.CONVERTED_TO_INVOICE && item.status === QuotationStatus.ACCEPTED && (
              <Button variant="ghost" size="icon" onClick={() => handleConvert(item)} title="Convert to Invoice">
                <FileText className="h-4 w-4 text-gray-500 hover:text-purple-600" />
              </Button>
            )}
            <Button variant="ghost" size="icon" onClick={() => handleDuplicate(item)} title="Duplicate">
              <Copy className="h-4 w-4 text-gray-500 hover:text-indigo-600" />
            </Button>
            {item.status === QuotationStatus.DRAFT && (
              <Button variant="ghost" size="icon" onClick={() => handleDelete(item)} title="Delete">
                <Trash2 className="h-4 w-4 text-gray-500 hover:text-red-600" />
              </Button>
            )}
          </div>
        )}
      />

      <ConfirmationDialog
        isOpen={isDeleteDialogOpen}
        title="Delete Quotation"
        message={`Are you sure you want to delete quotation ${quotationToDelete?.document_number}? This action cannot be undone.`}
        onConfirm={() => quotationToDelete && deleteMutation.mutate(quotationToDelete.id)}
        onCancel={() => setIsDeleteDialogOpen(false)}
        isLoading={deleteMutation.isPending}
      />
    </div>
  );
}
