import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { companiesApi } from '@/api/companies';
import { useCompanyStore } from '@/stores/companyStore';
import { Building, Trash2, LogIn } from 'lucide-react';
import { Button } from '@/components/ui/button';

export function CompanySelect() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { setActiveCompany, clearCompany } = useCompanyStore();
  
  const [selectedCompanyId, setSelectedCompanyId] = useState<string | null>(null);
  const [isDeleteModalOpen, setIsDeleteModalOpen] = useState(false);
  const [deleteConfirmationText, setDeleteConfirmationText] = useState('');

  const { data: companies, isLoading, isError } = useQuery({
    queryKey: ['companies'],
    queryFn: companiesApi.getCompanies,
  });

  const selectedCompany = companies?.find(c => c.id === selectedCompanyId);

  const deleteMutation = useMutation({
    mutationFn: (id: string) => companiesApi.deleteCompany(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['companies'] });
      setIsDeleteModalOpen(false);
      setSelectedCompanyId(null);
      setDeleteConfirmationText('');
      alert('Company permanently deleted.');
    },
    onError: (error: any) => {
      alert(`Failed to delete company: ${error.message}`);
    }
  });

  const handleEnterCompany = () => {
    if (selectedCompany) {
      setActiveCompany(selectedCompany);
      navigate('/app/dashboard');
    }
  };

  const handleDeleteSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (selectedCompany && deleteConfirmationText === selectedCompany.name) {
      deleteMutation.mutate(selectedCompany.id);
    }
  };

  if (isLoading) return <div className="text-center py-4 text-slate-500 dark:text-slate-400">Loading companies...</div>;
  
  if (isError) return <div className="text-center py-4 text-red-500">Error loading companies</div>;

  if (companies?.length === 0) {
    return (
      <div className="text-center py-8">
        <div className="mb-4 inline-flex items-center justify-center w-16 h-16 rounded-full bg-blue-100 text-blue-600">
          <Building size={32} />
        </div>
        <h3 className="text-lg font-medium text-slate-900 dark:text-white mb-2">Welcome to ZenithX ERP</h3>
        <p className="text-slate-500 dark:text-slate-400 mb-6 max-w-sm mx-auto">
          To get started, you need to set up your first company profile.
        </p>
        <button
          onClick={() => navigate('/onboarding/company')}
          className="inline-flex justify-center py-2 px-6 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors"
        >
          Create your first company
        </button>
      </div>
    );
  }

  return (
    <div>
      <h3 className="text-lg font-medium text-slate-900 dark:text-white mb-4">Select Company</h3>
      <div className="space-y-3 mb-6">
        {companies?.map(company => (
          <button
            key={company.id}
            onClick={() => setSelectedCompanyId(company.id)}
            onDoubleClick={() => {
              setActiveCompany(company);
              navigate('/app/dashboard');
            }}
            className={`w-full flex items-center p-4 border rounded-lg transition-all text-left ${
              selectedCompanyId === company.id 
                ? 'border-blue-500 bg-blue-50 ring-1 ring-blue-500' 
                : 'border-slate-200 dark:border-slate-800 hover:border-blue-400 hover:shadow-sm'
            }`}
          >
            <div className={`h-10 w-10 rounded-full flex items-center justify-center mr-4 shrink-0 ${
              selectedCompanyId === company.id ? 'bg-blue-600 text-white' : 'bg-blue-100 text-blue-600'
            }`}>
              <Building size={20} />
            </div>
            <div className="flex-1">
              <div className="font-medium text-slate-900 dark:text-white">{company.name}</div>
              {company.gstin && <div className="text-sm text-slate-500 dark:text-slate-400">GSTIN: {company.gstin}</div>}
            </div>
          </button>
        ))}
      </div>
      
      {selectedCompanyId && (
        <div className="flex space-x-3 mb-6 p-4 bg-slate-50 dark:bg-slate-800/50 rounded-lg border border-slate-200 dark:border-slate-800">
          <Button 
            className="flex-1 bg-blue-600 hover:bg-blue-700 text-white"
            onClick={handleEnterCompany}
          >
            <LogIn className="w-4 h-4 mr-2" />
            Enter {selectedCompany?.name}
          </Button>
          <Button 
            variant="destructive"
            onClick={() => {
              setDeleteConfirmationText('');
              setIsDeleteModalOpen(true);
            }}
          >
            <Trash2 className="w-4 h-4" />
          </Button>
        </div>
      )}
      
      <div className="border-t border-slate-200 dark:border-slate-800 pt-4">
        <button
          onClick={() => {
            clearCompany();
            navigate('/onboarding/company');
          }}
          className="w-full flex justify-center items-center py-3 px-4 border border-dashed border-slate-300 rounded-lg text-sm font-medium text-blue-600 hover:bg-slate-50 dark:bg-slate-800/50 hover:border-blue-300 transition-colors"
        >
          + Add New Company
        </button>
      </div>

      {isDeleteModalOpen && selectedCompany && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white dark:bg-[#111827] rounded-lg shadow-xl max-w-md w-full p-6 text-left">
            <h3 className="text-lg font-bold text-red-600 mb-2">Delete Company?</h3>
            <p className="text-sm text-slate-600 dark:text-slate-400 mb-4">
              This action is <strong>permanent</strong> and will irreversibly delete all data associated with this company (Customers, Vendors, Invoices, etc).
            </p>
            <p className="text-sm text-slate-600 dark:text-slate-400 mb-4">
              To confirm, type <strong>{selectedCompany.name}</strong> below:
            </p>
            <form onSubmit={handleDeleteSubmit}>
              <input
                type="text"
                value={deleteConfirmationText}
                onChange={(e) => setDeleteConfirmationText(e.target.value)}
                className="w-full p-2 border border-slate-300 rounded mb-4"
                placeholder={selectedCompany.name}
              />
              <div className="flex justify-end space-x-3">
                <Button 
                  type="button" 
                  variant="outline" 
                  onClick={() => setIsDeleteModalOpen(false)}
                >
                  Cancel
                </Button>
                <Button 
                  type="submit" 
                  variant="destructive"
                  disabled={deleteConfirmationText !== selectedCompany.name || deleteMutation.isPending}
                >
                  {deleteMutation.isPending ? 'Deleting...' : 'Permanently Delete'}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
