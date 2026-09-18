import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Package, Plus, Edit, Trash2 } from 'lucide-react';
import { productApi } from '@/api/products';
import { useCompanyStore } from '@/stores/companyStore';
import { DataTable, type Column } from '@/components/master-data/DataTable';
import { ConfirmationDialog } from '@/components/master-data/ConfirmationDialog';
import { FormModal } from '@/components/master-data/FormModal';
import { ProductForm } from '@/components/master-data/ProductForm';
import type { Product } from '@/types/masterData';
import { Button } from '@/components/ui/button';

export default function ProductsPage() {
  const queryClient = useQueryClient();
  const { activeCompany } = useCompanyStore();
  
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState<Product | undefined>(undefined);
  
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false);
  const [productToDelete, setProductToDelete] = useState<Product | null>(null);

  React.useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(1);
    }, 500);
    return () => clearTimeout(timer);
  }, [search]);

  const { data, isLoading, error } = useQuery({
    queryKey: ['products', activeCompany?.id, page, debouncedSearch],
    queryFn: () => productApi.getAll({ page, per_page: 10, search: debouncedSearch }),
    enabled: !!activeCompany?.id,
  });

  const createMutation = useMutation({
    mutationFn: productApi.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['products', activeCompany?.id] });
      setIsFormOpen(false);
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: any }) => productApi.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['products', activeCompany?.id] });
      setIsFormOpen(false);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: productApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['products', activeCompany?.id] });
      setIsDeleteDialogOpen(false);
      setProductToDelete(null);
    },
  });

  const handleCreate = () => {
    setEditingProduct(undefined);
    setIsFormOpen(true);
  };

  const handleEdit = (product: Product) => {
    setEditingProduct(product);
    setIsFormOpen(true);
  };

  const handleDelete = (product: Product) => {
    setProductToDelete(product);
    setIsDeleteDialogOpen(true);
  };

  const handleFormSubmit = async (formData: any) => {
    if (editingProduct) {
      await updateMutation.mutateAsync({ id: editingProduct.id, data: formData });
    } else {
      await createMutation.mutateAsync(formData);
    }
  };

  const columns: Column<Product>[] = [
    { key: 'name', header: 'Name', render: (p) => <span className="font-medium text-gray-900 dark:text-white">{p.name}</span> },
    { key: 'sku', header: 'SKU', render: (p) => p.sku || '-' },
    { key: 'category', header: 'Category', render: (p) => p.category || '-' },
    { key: 'selling_price', header: 'Price', render: (p) => `₹${p.selling_price.toFixed(2)}` },
    { key: 'current_stock', header: 'Stock', render: (p) => p.track_inventory ? `${p.current_stock.toFixed(2)} ${p.unit_of_measure}` : 'N/A' },
  ];

  if (!activeCompany) {
    return <div className="p-8 text-center text-gray-500 dark:text-gray-400 dark:text-gray-500">Please select a company first.</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-gray-900 dark:text-white flex items-center gap-2">
            <Package className="h-6 w-6 text-blue-600" />
            Products
          </h1>
          <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500">
            Manage your inventory and products
          </p>
        </div>
        <div className="flex flex-col sm:flex-row gap-2 w-full sm:w-auto">
          <Button onClick={handleCreate} className="w-full sm:w-auto">
            <Plus className="h-4 w-4 mr-2" />
            Add Product
          </Button>
        </div>
      </div>

      <div id="products-list-area" className="print-content">

      {error && (
        <div className="bg-red-50 text-red-600 p-4 rounded-md">
          Failed to load products. Please try again.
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
        title={editingProduct ? 'Edit Product' : 'Add New Product'}
        onClose={() => setIsFormOpen(false)}
      >
        <ProductForm
          initialData={editingProduct}
          onSubmit={handleFormSubmit}
          onCancel={() => setIsFormOpen(false)}
          isLoading={createMutation.isPending || updateMutation.isPending}
        />
      </FormModal>

      <ConfirmationDialog
        isOpen={isDeleteDialogOpen}
        title="Delete Product"
        message={`Are you sure you want to delete ${productToDelete?.name}? This action cannot be undone.`}
        onConfirm={() => productToDelete && deleteMutation.mutate(productToDelete.id)}
        onCancel={() => setIsDeleteDialogOpen(false)}
        isLoading={deleteMutation.isPending}
      />
    </div>
  );
}
