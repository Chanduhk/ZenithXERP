import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Search, Plus, Eye } from 'lucide-react';
import { getVendorReturns } from '@/api/vendorReturns';
import { useCompanyStore } from '@/stores/companyStore';
import { DataTable, type Column } from '@/components/master-data/DataTable';
import { Button } from '@/components/ui/button';
import type { VendorReturn } from '@/api/vendorReturns';
import { formatCurrency } from '@/lib/utils';
import { formatDate } from '@/utils/dateUtils';

export default function VendorReturnListPage() {
  const navigate = useNavigate();
  const { activeCompany } = useCompanyStore();
  
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');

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
    queryKey: ['vendor-returns', activeCompany?.id, page, debouncedSearch],
    queryFn: () => getVendorReturns(debouncedSearch), // Update API function if it supports page parameter
    enabled: !!activeCompany?.id,
  });

  const handleCreate = () => {
    navigate('/app/purchases/vendor-returns/new');
  };

  const handleView = (vendorReturn: VendorReturn) => {
    navigate(`/app/purchases/vendor-returns/${vendorReturn.id}`);
  };

  const columns: Column<VendorReturn>[] = [
    { key: 'return_number', header: 'Return Number', render: (r) => <span className="font-medium text-brand-600">{r.return_number}</span> },
    { key: 'return_date', header: 'Date', render: (r) => formatDate(r.return_date) },
    { key: 'vendor', header: 'Vendor', render: (r) => r.vendor?.name || 'Unknown' },
    { key: 'status', header: 'Status', render: (r) => (
      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium capitalize
        ${r.status === 'posted' ? 'bg-green-100 text-green-800' : 
          r.status === 'cancelled' ? 'bg-red-100 text-red-800' : 
          'bg-gray-100 text-gray-800 dark:text-gray-200'}`}
      >
        {r.status}
      </span>
    ) },
    { key: 'total_amount', header: 'Amount', render: (r) => <span className="font-medium text-gray-900 dark:text-white">{formatCurrency(r.total_amount)}</span> },
  ];

  if (!activeCompany) {
    return <div className="p-6 text-center text-gray-500 dark:text-gray-400 dark:text-gray-500">Please select a company to view vendor returns.</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Vendor Returns</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500 mt-1">Manage vendor returns and debit notes</p>
        </div>
        <Button onClick={handleCreate} className="flex items-center gap-2">
          <Plus className="w-4 h-4" />
          New Vendor Return
        </Button>
      </div>

      <div className="bg-white dark:bg-[#111827] rounded-xl shadow-sm border border-gray-200 dark:border-slate-800">
        <div className="p-4 border-b border-gray-200 dark:border-slate-800 flex flex-col sm:flex-row gap-4 justify-between items-center bg-gray-50 dark:bg-slate-800/50/50 rounded-t-xl">
          <div className="relative w-full sm:w-96">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400 dark:text-gray-500" />
            <input
              type="text"
              placeholder="Search returns..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2 border border-gray-300 dark:border-slate-700 rounded-lg text-sm focus:ring-2 focus:ring-brand-500 focus:border-brand-500 bg-white dark:bg-[#111827]"
            />
          </div>
        </div>

        {error ? (
          <div className="p-8 text-center text-red-500">
            Failed to load vendor returns. Please try again.
          </div>
        ) : (
          <DataTable
            columns={columns}
            data={data?.items || []}
            isLoading={isLoading}
            onRowClick={handleView}
            keyExtractor={(r) => r.id!}
            search={search}
            onSearchChange={setSearch}
            page={page}
            totalPages={Math.ceil((data?.total || 0) / 10) || 1}
            onPageChange={setPage}
            actions={(r) => (
              <div className="flex items-center justify-end gap-2">
                <Button variant="outline" size="sm" onClick={(e) => { e.stopPropagation(); handleView(r); }} className="text-gray-600 dark:text-gray-300">
                  <Eye className="w-4 h-4" />
                </Button>
              </div>
            )}
          />
        )}
      </div>
    </div>
  );
}
