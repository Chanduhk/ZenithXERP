import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Truck, Plus, Edit, Trash2 } from 'lucide-react';
import { vendorApi } from '@/api/vendors';
import { useCompanyStore } from '@/stores/companyStore';
import { DataTable, type Column } from '@/components/master-data/DataTable';
import { ConfirmationDialog } from '@/components/master-data/ConfirmationDialog';
import { FormModal } from '@/components/master-data/FormModal';
import { VendorForm } from '@/components/master-data/VendorForm';
import type { Vendor } from '@/types/masterData';
import { Button } from '@/components/ui/button';

export default function VendorsPage() {
  const queryClient = useQueryClient();
  const { activeCompany } = useCompanyStore();
  
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingVendor, setEditingVendor] = useState<Vendor | undefined>(undefined);
  
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false);
  const [vendorToDelete, setVendorToDelete] = useState<Vendor | null>(null);

  React.useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(1);
    }, 500);
    return () => clearTimeout(timer);
  }, [search]);

  const { data, isLoading, error } = useQuery({
    queryKey: ['vendors', activeCompany?.id, page, debouncedSearch],
    queryFn: () => vendorApi.getAll({ page, per_page: 10, search: debouncedSearch }),
    enabled: !!activeCompany?.id,
  });

  const createMutation = useMutation({
    mutationFn: vendorApi.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['vendors', activeCompany?.id] });
      setIsFormOpen(false);
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: any }) => vendorApi.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['vendors', activeCompany?.id] });
      setIsFormOpen(false);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: vendorApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['vendors', activeCompany?.id] });
      setIsDeleteDialogOpen(false);
      setVendorToDelete(null);
    },
  });

  const handleCreate = () => {
    setEditingVendor(undefined);
    setIsFormOpen(true);
  };

  const handleEdit = (vendor: Vendor) => {
    setEditingVendor(vendor);
    setIsFormOpen(true);
  };

  const handleDelete = (vendor: Vendor) => {
    setVendorToDelete(vendor);
    setIsDeleteDialogOpen(true);
  };

  const handleFormSubmit = async (formData: any) => {
    if (editingVendor) {
      await updateMutation.mutateAsync({ id: editingVendor.id, data: formData });
    } else {
      await createMutation.mutateAsync(formData);
    }
  };

  const columns: Column<Vendor>[] = [
    { key: 'name', header: 'Name', render: (v) => <span className="font-medium text-gray-900 dark:text-white">{v.name}</span> },
    { key: 'vendor_type', header: 'Type', render: (v) => <span className="capitalize text-gray-500 dark:text-gray-400 dark:text-gray-500">{v.vendor_type?.replace('_', ' ')}</span> },
    { key: 'email', header: 'Email' },
    { key: 'phone', header: 'Phone' },
    { key: 'city', header: 'City', render: (v) => v.city || '-' },
  ];

  if (!activeCompany) {
    return <div className="p-8 text-center text-gray-500 dark:text-gray-400 dark:text-gray-500">Please select a company first.</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-gray-900 dark:text-white flex items-center gap-2">
            <Truck className="h-6 w-6 text-blue-600" />
            Vendors
          </h1>
          <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500">
            Manage your suppliers and contractors
          </p>
        </div>
        <div className="flex flex-col sm:flex-row gap-2 w-full sm:w-auto">
          <Button onClick={handleCreate} className="w-full sm:w-auto">
            <Plus className="h-4 w-4 mr-2" />
            Add Vendor
          </Button>
        </div>
      </div>

      <div id="vendors-list-area" className="print-content">

      {error && (
        <div className="bg-red-50 text-red-600 p-4 rounded-md">
          Failed to load vendors. Please try again.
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
        title={editingVendor ? 'Edit Vendor' : 'Add New Vendor'}
        onClose={() => setIsFormOpen(false)}
      >
        <VendorForm
          initialData={editingVendor}
          onSubmit={handleFormSubmit}
          onCancel={() => setIsFormOpen(false)}
          isLoading={createMutation.isPending || updateMutation.isPending}
        />
      </FormModal>

      <ConfirmationDialog
        isOpen={isDeleteDialogOpen}
        title="Delete Vendor"
        message={`Are you sure you want to delete ${vendorToDelete?.name}? This action cannot be undone.`}
        onConfirm={() => vendorToDelete && deleteMutation.mutate(vendorToDelete.id)}
        onCancel={() => setIsDeleteDialogOpen(false)}
        isLoading={deleteMutation.isPending}
      />
    </div>
  );
}
