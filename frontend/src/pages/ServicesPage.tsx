import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Briefcase, Plus, Edit, Trash2 } from 'lucide-react';
import { serviceApi } from '@/api/services';
import { useCompanyStore } from '@/stores/companyStore';
import { DataTable, type Column } from '@/components/master-data/DataTable';
import { ConfirmationDialog } from '@/components/master-data/ConfirmationDialog';
import { FormModal } from '@/components/master-data/FormModal';
import { ServiceForm } from '@/components/master-data/ServiceForm';
import type { Service } from '@/types/masterData';
import { Button } from '@/components/ui/button';

export default function ServicesPage() {
  const queryClient = useQueryClient();
  const { activeCompany } = useCompanyStore();
  
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingService, setEditingService] = useState<Service | undefined>(undefined);
  
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false);
  const [serviceToDelete, setServiceToDelete] = useState<Service | null>(null);

  React.useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(1);
    }, 500);
    return () => clearTimeout(timer);
  }, [search]);

  const { data, isLoading, error } = useQuery({
    queryKey: ['services', activeCompany?.id, page, debouncedSearch],
    queryFn: () => serviceApi.getAll({ page, per_page: 10, search: debouncedSearch }),
    enabled: !!activeCompany?.id,
  });

  const createMutation = useMutation({
    mutationFn: serviceApi.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['services', activeCompany?.id] });
      setIsFormOpen(false);
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: any }) => serviceApi.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['services', activeCompany?.id] });
      setIsFormOpen(false);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: serviceApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['services', activeCompany?.id] });
      setIsDeleteDialogOpen(false);
      setServiceToDelete(null);
    },
  });

  const handleCreate = () => {
    setEditingService(undefined);
    setIsFormOpen(true);
  };

  const handleEdit = (service: Service) => {
    setEditingService(service);
    setIsFormOpen(true);
  };

  const handleDelete = (service: Service) => {
    setServiceToDelete(service);
    setIsDeleteDialogOpen(true);
  };

  const handleFormSubmit = async (formData: any) => {
    if (editingService) {
      await updateMutation.mutateAsync({ id: editingService.id, data: formData });
    } else {
      await createMutation.mutateAsync(formData);
    }
  };

  const columns: Column<Service>[] = [
    { key: 'name', header: 'Name', render: (s) => <span className="font-medium text-gray-900 dark:text-white">{s.name}</span> },
    { key: 'category', header: 'Category', render: (s) => s.category || '-' },
    { key: 'unit_of_measure', header: 'Unit' },
    { key: 'selling_price', header: 'Price', render: (s) => `₹${s.selling_price.toFixed(2)}` },
  ];

  if (!activeCompany) {
    return <div className="p-8 text-center text-gray-500 dark:text-gray-400 dark:text-gray-500">Please select a company first.</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-gray-900 dark:text-white flex items-center gap-2">
            <Briefcase className="h-6 w-6 text-blue-600" />
            Services
          </h1>
          <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500">
            Manage your service offerings
          </p>
        </div>
        <div className="flex flex-col sm:flex-row gap-2 w-full sm:w-auto">
          <Button onClick={handleCreate} className="w-full sm:w-auto">
            <Plus className="h-4 w-4 mr-2" />
            Add Service
          </Button>
        </div>
      </div>

      <div id="services-list-area" className="print-content">

      {error && (
        <div className="bg-red-50 text-red-600 p-4 rounded-md">
          Failed to load services. Please try again.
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
        title={editingService ? 'Edit Service' : 'Add New Service'}
        onClose={() => setIsFormOpen(false)}
      >
        <ServiceForm
          initialData={editingService}
          onSubmit={handleFormSubmit}
          onCancel={() => setIsFormOpen(false)}
          isLoading={createMutation.isPending || updateMutation.isPending}
        />
      </FormModal>

      <ConfirmationDialog
        isOpen={isDeleteDialogOpen}
        title="Delete Service"
        message={`Are you sure you want to delete ${serviceToDelete?.name}? This action cannot be undone.`}
        onConfirm={() => serviceToDelete && deleteMutation.mutate(serviceToDelete.id)}
        onCancel={() => setIsDeleteDialogOpen(false)}
        isLoading={deleteMutation.isPending}
      />
    </div>
  );
}
