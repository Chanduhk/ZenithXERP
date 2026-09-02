import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { FileText, Plus, Trash2, FileOutput, Edit, CreditCard, History, Eye } from 'lucide-react';
import { getInvoices, deleteInvoice, getInvoicePdf, getPaymentHistory } from '@/api/invoices';
import { useCompanyStore } from '@/stores/companyStore';
import { DataTable, type Column } from '@/components/master-data/DataTable';
import { ConfirmationDialog } from '@/components/master-data/ConfirmationDialog';
import { Button } from '@/components/ui/button';
import { PaymentModal } from '@/components/billing/PaymentModal';
import { PaymentHistoryModal } from '@/components/billing/PaymentHistoryModal';
import type { InvoiceListResponse, PaymentResponse } from '@/types/invoice';
import { InvoiceStatus } from '@/types/invoice';

export default function InvoicesPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { activeCompany } = useCompanyStore();
  
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false);
  const [invoiceToDelete, setInvoiceToDelete] = useState<InvoiceListResponse | null>(null);
  
  const [isPaymentModalOpen, setIsPaymentModalOpen] = useState(false);
  const [isHistoryModalOpen, setIsHistoryModalOpen] = useState(false);
  const [selectedInvoice, setSelectedInvoice] = useState<InvoiceListResponse | null>(null);
  const [paymentHistory, setPaymentHistory] = useState<PaymentResponse[]>([]);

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
    queryKey: ['invoices', activeCompany?.id, page, debouncedSearch],
    queryFn: () => getInvoices({ search: debouncedSearch, page }),
    enabled: !!activeCompany?.id,
  });

  // Mutations
  const deleteMutation = useMutation({
    mutationFn: deleteInvoice,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['invoices', activeCompany?.id] });
      setIsDeleteDialogOpen(false);
      setInvoiceToDelete(null);
    },
  });

  // Handlers
  const handleCreate = () => {
    navigate('/app/invoices/new');
  };

  const handleView = (invoice: InvoiceListResponse) => {
    navigate(`/app/invoices/${invoice.id}`);
  };

  const handleEdit = (invoice: InvoiceListResponse) => {
    navigate(`/app/invoices/${invoice.id}/edit`);
  };

  const handleDelete = (invoice: InvoiceListResponse) => {
    setInvoiceToDelete(invoice);
    setIsDeleteDialogOpen(true);
  };

  const handleExportPDF = async (invoice: InvoiceListResponse) => {
    try {
      const blob = await getInvoicePdf(invoice.id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `Invoice_${invoice.invoice_number}.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Failed to export PDF:', error);
    }
  };

  const handleRecordPayment = (invoice: InvoiceListResponse) => {
    setSelectedInvoice(invoice);
    setIsPaymentModalOpen(true);
  };

  const handleViewPaymentHistory = async (invoice: InvoiceListResponse) => {
    setSelectedInvoice(invoice);
    try {
      const history = await getPaymentHistory(invoice.id);
      setPaymentHistory(history);
      setIsHistoryModalOpen(true);
    } catch (error) {
      console.error('Failed to load payment history:', error);
    }
  };

  const getStatusColor = (status: InvoiceStatus) => {
    switch (status) {
      case InvoiceStatus.DRAFT: return 'bg-gray-100 text-gray-800';
      case InvoiceStatus.SENT: return 'bg-blue-100 text-blue-800';
      case InvoiceStatus.PARTIALLY_PAID: return 'bg-orange-100 text-orange-800';
      case InvoiceStatus.PAID: return 'bg-green-100 text-green-800';
      case InvoiceStatus.OVERDUE: return 'bg-red-100 text-red-800';
      case InvoiceStatus.CANCELLED: return 'bg-slate-100 text-slate-800';
      case InvoiceStatus.POSTED: return 'bg-purple-100 text-purple-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR'
    }).format(amount);
  };

  const columns: Column<InvoiceListResponse>[] = [
    { key: 'invoice_number', header: 'Invoice No.', render: (i) => <span className="font-medium text-gray-900">{i.invoice_number}</span> },
    { key: 'customer', header: 'Customer', render: (i) => i.customer?.name || '-' },
    { key: 'invoice_date', header: 'Date', render: (i) => new Date(i.invoice_date).toLocaleDateString() },
    { key: 'grand_total', header: 'Total', render: (i) => formatCurrency(i.grand_total) },
    { key: 'balance_due', header: 'Balance', render: (i) => <span className={i.balance_due > 0 ? "text-orange-600 font-medium" : "text-green-600 font-medium"}>{formatCurrency(i.balance_due)}</span> },
    { 
      key: 'status', 
      header: 'Status', 
      render: (i) => (
        <span className={`px-2 py-1 inline-flex text-xs leading-5 font-semibold rounded-full uppercase ${getStatusColor(i.status)}`}>
          {i.status.replace('_', ' ')}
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
            Invoices
          </h1>
          <p className="text-sm text-gray-500">
            Create and manage sales invoices
          </p>
        </div>
        <Button onClick={handleCreate} className="w-full sm:w-auto">
          <Plus className="h-4 w-4 mr-2" />
          Create Invoice
        </Button>
      </div>

      {error && (
        <div className="bg-red-50 text-red-600 p-4 rounded-md">
          Failed to load invoices. Please try again.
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
            <Button variant="ghost" size="icon" onClick={() => handleEdit(item)} title="Edit">
              <Edit className="h-4 w-4 text-gray-500 hover:text-orange-600" />
            </Button>
            <Button variant="ghost" size="icon" onClick={() => handleExportPDF(item)} title="Export PDF">
              <FileOutput className="h-4 w-4 text-gray-500 hover:text-green-600" />
            </Button>
            {item.balance_due > 0 && item.status !== InvoiceStatus.CANCELLED && (
              <Button variant="ghost" size="icon" onClick={() => handleRecordPayment(item)} title="Record Payment">
                <CreditCard className="h-4 w-4 text-gray-500 hover:text-blue-600" />
              </Button>
            )}
            <Button variant="ghost" size="icon" onClick={() => handleViewPaymentHistory(item)} title="Payment History">
              <History className="h-4 w-4 text-gray-500 hover:text-indigo-600" />
            </Button>
            <Button variant="ghost" size="icon" onClick={() => handleDelete(item)} title="Delete">
              <Trash2 className="h-4 w-4 text-gray-500 hover:text-red-600" />
            </Button>
          </div>
        )}
      />

      <ConfirmationDialog
        isOpen={isDeleteDialogOpen}
        title="Delete Invoice"
        message={`Are you sure you want to delete invoice ${invoiceToDelete?.invoice_number}? This will also restock any inventory associated with this invoice. This action cannot be undone.`}
        onConfirm={() => invoiceToDelete && deleteMutation.mutate(invoiceToDelete.id)}
        onCancel={() => setIsDeleteDialogOpen(false)}
        isLoading={deleteMutation.isPending}
      />

      {selectedInvoice && (
        <PaymentModal
          isOpen={isPaymentModalOpen}
          onClose={() => {
            setIsPaymentModalOpen(false);
            setSelectedInvoice(null);
          }}
          invoiceId={selectedInvoice.id}
          invoiceNumber={selectedInvoice.invoice_number}
          balanceDue={selectedInvoice.balance_due}
        />
      )}

      {selectedInvoice && (
        <PaymentHistoryModal
          isOpen={isHistoryModalOpen}
          onClose={() => {
            setIsHistoryModalOpen(false);
            setSelectedInvoice(null);
          }}
          invoiceNumber={selectedInvoice.invoice_number}
          payments={paymentHistory}
        />
      )}
    </div>
  );
}
