import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Users, Plus, Edit, Trash2 } from 'lucide-react';
import { customerApi } from '@/api/customers';
import { useCompanyStore } from '@/stores/companyStore';
import { DataTable, type Column } from '@/components/master-data/DataTable';
import { ConfirmationDialog } from '@/components/master-data/ConfirmationDialog';
import { FormModal } from '@/components/master-data/FormModal';
import { CustomerForm } from '@/components/master-data/CustomerForm';
import type { Customer } from '@/types/masterData';
import { Button } from '@/components/ui/button';

export default function CustomersPage() {
  const queryClient = useQueryClient();
  const { activeCompany } = useCompanyStore();
  
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingCustomer, setEditingCustomer] = useState<Customer | undefined>(undefined);
  
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false);
  const [customerToDelete, setCustomerToDelete] = useState<Customer | null>(null);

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
    queryKey: ['customers', activeCompany?.id, page, debouncedSearch],
    queryFn: () => customerApi.getAll({ page, per_page: 10, search: debouncedSearch }),
    enabled: !!activeCompany?.id,
  });

  // Mutations
  const createMutation = useMutation({
    mutationFn: customerApi.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['customers', activeCompany?.id] });
      setIsFormOpen(false);
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: any }) => customerApi.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['customers', activeCompany?.id] });
      setIsFormOpen(false);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: customerApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['customers', activeCompany?.id] });
      setIsDeleteDialogOpen(false);
      setCustomerToDelete(null);
    },
  });

  // Handlers
  const handleCreate = () => {
    setEditingCustomer(undefined);
    setIsFormOpen(true);
  };

  const handleEdit = (customer: Customer) => {
    setEditingCustomer(customer);
    setIsFormOpen(true);
  };

  const handleDelete = (customer: Customer) => {
    setCustomerToDelete(customer);
    setIsDeleteDialogOpen(true);
  };

  const handleFormSubmit = async (formData: any) => {
    if (editingCustomer) {
      await updateMutation.mutateAsync({ id: editingCustomer.id, data: formData });
    } else {
      await createMutation.mutateAsync(formData);
    }
  };

  const columns: Column<Customer>[] = [
    { key: 'name', header: 'Name', render: (c) => <span className="font-medium text-gray-900 dark:text-white">{c.name}</span> },
    { key: 'customer_type', header: 'Type', render: (c) => <span className="capitalize text-gray-500 dark:text-gray-400 dark:text-gray-500">{c.customer_type}</span> },
    { key: 'email', header: 'Email' },
    { key: 'phone', header: 'Phone' },
    { key: 'billing_city', header: 'City', render: (c) => c.billing_city || '-' },
  ];

  if (!activeCompany) {
    return <div className="p-8 text-center text-gray-500 dark:text-gray-400 dark:text-gray-500">Please select a company first.</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-gray-900 dark:text-white flex items-center gap-2">
            <Users className="h-6 w-6 text-blue-600" />
            Customers
          </h1>
          <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500">
            Manage your customers and clients
          </p>
        </div>
        <div className="flex flex-col sm:flex-row gap-2 w-full sm:w-auto">
          <Button onClick={handleCreate} className="w-full sm:w-auto">
            <Plus className="h-4 w-4 mr-2" />
            Add Customer
          </Button>
        </div>
      </div>

      <div id="customers-list-area" className="print-content">

      {error && (
        <div className="bg-red-50 text-red-600 p-4 rounded-md">
          Failed to load customers. Please try again.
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
          <div className="flex items-center justify-end gap-2">
            <Button variant="ghost" size="icon" onClick={() => handleEdit(item)}>
              <Edit className="h-4 w-4 text-gray-500 dark:text-gray-400 dark:text-gray-500 hover:text-blue-600" />
            </Button>
            <Button variant="ghost" size="icon" onClick={() => handleDelete(item)}>
              <Trash2 className="h-4 w-4 text-gray-500 dark:text-gray-400 dark:text-gray-500 hover:text-red-600" />
            </Button>
          </div>
        )}
      />
      </div>

      <FormModal
        isOpen={isFormOpen}
        title={editingCustomer ? 'Edit Customer' : 'Add New Customer'}
        onClose={() => setIsFormOpen(false)}
      >
        <CustomerForm
          initialData={editingCustomer}
          onSubmit={handleFormSubmit}
          onCancel={() => setIsFormOpen(false)}
          isLoading={createMutation.isPending || updateMutation.isPending}
        />
      </FormModal>

      <ConfirmationDialog
        isOpen={isDeleteDialogOpen}
        title="Delete Customer"
        message={`Are you sure you want to delete ${customerToDelete?.name}? This action cannot be undone.`}
        onConfirm={() => customerToDelete && deleteMutation.mutate(customerToDelete.id)}
        onCancel={() => setIsDeleteDialogOpen(false)}
        isLoading={deleteMutation.isPending}
      />
    </div>
  );
}
