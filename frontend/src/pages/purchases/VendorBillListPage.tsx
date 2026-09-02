import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { FileText, Plus, Trash2, FileOutput, Edit, CreditCard, History, Eye } from 'lucide-react';
import { vendorBillsApi } from '@/api/vendorBills';
import { useCompanyStore } from '@/stores/companyStore';
import { DataTable, type Column } from '@/components/master-data/DataTable';
import { ConfirmationDialog } from '@/components/master-data/ConfirmationDialog';
import { Button } from '@/components/ui/button';
import { VendorPaymentModal } from '@/components/purchases/VendorPaymentModal';
import { VendorPaymentHistoryModal } from '@/components/purchases/VendorPaymentHistoryModal';
import type { VendorBillResponse, VendorPaymentResponse } from '@/types/vendorBill';

export default function VendorBillListPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { activeCompany } = useCompanyStore();
  
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false);
  const [billToDelete, setBillToDelete] = useState<VendorBillResponse | null>(null);
  
  const [isPaymentModalOpen, setIsPaymentModalOpen] = useState(false);
  const [isHistoryModalOpen, setIsHistoryModalOpen] = useState(false);
  const [selectedBill, setSelectedBill] = useState<VendorBillResponse | null>(null);
  const [paymentHistory, setPaymentHistory] = useState<VendorPaymentResponse[]>([]);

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
    queryKey: ['vendorBills', activeCompany?.id, page, debouncedSearch],
    queryFn: () => vendorBillsApi.getVendorBills({ search: debouncedSearch, page }),
    enabled: !!activeCompany?.id,
  });

  // Mutations
  const deleteMutation = useMutation({
    mutationFn: vendorBillsApi.deleteVendorBill,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['vendorBills', activeCompany?.id] });
      setIsDeleteDialogOpen(false);
      setBillToDelete(null);
    },
  });

  // Handlers
  const handleCreate = () => {
    navigate('/app/vendor-bills/new');
  };

  const handleView = (bill: VendorBillResponse) => {
    navigate(`/app/vendor-bills/${bill.id}`);
  };

  const handleEdit = (bill: VendorBillResponse) => {
    navigate(`/app/vendor-bills/${bill.id}/edit`);
  };

  const handleDelete = (bill: VendorBillResponse) => {
    setBillToDelete(bill);
    setIsDeleteDialogOpen(true);
  };

  const handleExportPDF = async (bill: VendorBillResponse) => {
    try {
      await vendorBillsApi.downloadPdf(bill.id, bill.bill_number);
    } catch (error) {
      console.error('Failed to export PDF:', error);
    }
  };

  const handleRecordPayment = (bill: VendorBillResponse) => {
    setSelectedBill(bill);
    setIsPaymentModalOpen(true);
  };

  const handleViewPaymentHistory = async (bill: VendorBillResponse) => {
    setSelectedBill(bill);
    try {
      const history = await vendorBillsApi.getPayments(bill.id);
      setPaymentHistory(history);
      setIsHistoryModalOpen(true);
    } catch (error) {
      console.error('Failed to load payment history:', error);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'unpaid': return 'bg-gray-100 text-gray-800';
      case 'partially_paid': return 'bg-orange-100 text-orange-800';
      case 'paid': return 'bg-green-100 text-green-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR'
    }).format(amount);
  };

  const columns: Column<any>[] = [
    { key: 'bill_number', header: 'Bill No.', render: (b: any) => <span className="font-medium text-gray-900">{b.bill_number}</span> },
    { key: 'vendor', header: 'Vendor', render: (b: any) => b.vendor_name || b.vendor_id },
    { key: 'bill_date', header: 'Date', render: (b: any) => new Date(b.bill_date).toLocaleDateString() },
    { key: 'total_amount', header: 'Total', render: (b: any) => formatCurrency(b.total_amount) },
    { key: 'balance_due', header: 'Balance', render: (b: any) => <span className={b.balance_due > 0 ? "text-orange-600 font-medium" : "text-green-600 font-medium"}>{formatCurrency(b.balance_due)}</span> },
    { 
      key: 'payment_status', 
      header: 'Status', 
      render: (b: any) => (
        <span className={`px-2 py-1 inline-flex text-xs leading-5 font-semibold rounded-full uppercase ${getStatusColor(b.payment_status)}`}>
          {b.payment_status.replace('_', ' ')}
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
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <FileText className="h-6 w-6 text-brand-600" />
            Vendor Bills
          </h1>
          <p className="text-sm text-gray-500 mt-1">Manage supplier bills and purchase payables.</p>
        </div>
        <Button onClick={handleCreate} className="w-full sm:w-auto">
          <Plus className="h-4 w-4 mr-2" />
          Create Bill
        </Button>
      </div>

      {error ? (
        <div className="bg-red-50 text-red-600 p-4 rounded-md">
          Failed to load vendor bills. Please try again.
        </div>
      ) : (
        <DataTable
          data={data?.items || []}
          columns={columns}
          keyExtractor={(item: any) => item.id}
          isLoading={isLoading}
          search={search}
          onSearchChange={setSearch}
          page={page}
          totalPages={data?.pages || 1}
          onPageChange={setPage}
          actions={(item: any) => (
            <div className="flex items-center justify-end gap-1">
              <Button variant="ghost" size="icon" onClick={() => handleView(item)} title="View">
                <Eye className="h-4 w-4 text-gray-500 hover:text-blue-600" />
              </Button>
              {item.payment_status === 'unpaid' && (
                <Button variant="ghost" size="icon" onClick={() => handleEdit(item)} title="Edit">
                  <Edit className="h-4 w-4 text-gray-500 hover:text-orange-600" />
                </Button>
              )}
              <Button variant="ghost" size="icon" onClick={() => handleExportPDF(item)} title="Export PDF">
                <FileOutput className="h-4 w-4 text-gray-500 hover:text-green-600" />
              </Button>
              {item.balance_due > 0 && (
                <Button variant="ghost" size="icon" onClick={() => handleRecordPayment(item)} title="Record Payment">
                  <CreditCard className="h-4 w-4 text-gray-500 hover:text-blue-600" />
                </Button>
              )}
              <Button variant="ghost" size="icon" onClick={() => handleViewPaymentHistory(item)} title="Payment History">
                <History className="h-4 w-4 text-gray-500 hover:text-indigo-600" />
              </Button>
              {item.payment_status === 'unpaid' && (
                <Button variant="ghost" size="icon" onClick={() => handleDelete(item)} title="Delete">
                  <Trash2 className="h-4 w-4 text-gray-500 hover:text-red-600" />
                </Button>
              )}
            </div>
          )}
        />
      )}

      <ConfirmationDialog
        isOpen={isDeleteDialogOpen}
        title="Delete Vendor Bill"
        message={`Are you sure you want to delete bill ${billToDelete?.bill_number}? This will reverse any stock additions associated with this bill.`}
        onConfirm={() => billToDelete && deleteMutation.mutate(billToDelete.id)}
        onCancel={() => setIsDeleteDialogOpen(false)}
        isLoading={deleteMutation.isPending}
      />

      <VendorPaymentModal
        isOpen={isPaymentModalOpen}
        onClose={() => setIsPaymentModalOpen(false)}
        billId={selectedBill?.id || ''}
        billNumber={selectedBill?.bill_number || ''}
        balanceDue={selectedBill?.balance_due || 0}
        onSuccess={() => {
          queryClient.invalidateQueries({ queryKey: ['vendorBills', activeCompany?.id] });
        }}
      />

      <VendorPaymentHistoryModal
        isOpen={isHistoryModalOpen}
        onClose={() => setIsHistoryModalOpen(false)}
        billNumber={selectedBill?.bill_number || ''}
        payments={paymentHistory}
      />
    </div>
  );
}
