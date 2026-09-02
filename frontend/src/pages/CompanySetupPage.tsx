import React, { useState, useEffect } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Save, AlertCircle } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useCompanyStore } from '@/stores/companyStore';
import { companiesApi } from '@/api/companies';
import { Button } from '@/components/ui/button';
import type { Company } from '@/types/company';

export default function CompanySetupPage() {
  const { activeCompany, setActiveCompany, clearCompany } = useCompanyStore();
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  
  const [formData, setFormData] = useState<Partial<Company>>({});
  const [isDirty, setIsDirty] = useState(false);
  const [logoUrl, setLogoUrl] = useState<string | null>(null);
  const fileInputRef = React.useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (activeCompany) {
      setFormData({ ...activeCompany });
      setIsDirty(false);
    }
  }, [activeCompany]);

  useEffect(() => {
    let currentUrl: string | null = null;
    if (activeCompany?.logo_path) {
      import('@/api/client').then(({ apiClient }) => {
        apiClient.get(`/companies/${activeCompany.id}/logo`, { responseType: 'blob' })
          .then(response => {
            currentUrl = URL.createObjectURL(response.data);
            setLogoUrl(currentUrl);
          })
          .catch(err => console.error("Failed to fetch logo", err));
      });
    } else {
      setLogoUrl(null);
    }
    
    return () => {
      if (currentUrl) {
        URL.revokeObjectURL(currentUrl);
      }
    };
  }, [activeCompany?.id, activeCompany?.logo_path]);

  const isNewCompany = !activeCompany;

  const saveMutation = useMutation({
    mutationFn: (data: Partial<Company>) => 
      isNewCompany 
        ? companiesApi.createCompany(data)
        : companiesApi.updateCompany(activeCompany!.id, data),
    onSuccess: (savedCompany) => {
      setActiveCompany(savedCompany);
      queryClient.invalidateQueries({ queryKey: ['companies'] });
      setIsDirty(false);
      if (isNewCompany) {
        alert('Company created successfully!');
        navigate('/app/dashboard');
      } else {
        alert('Company profile updated successfully.');
      }
    },
    onError: (error: any) => {
      alert(`Failed to save company: ${error.message}`);
    }
  });

  const deleteMutation = useMutation({
    mutationFn: () => companiesApi.deleteCompany(activeCompany!.id),
    onSuccess: () => {
      clearCompany();
      queryClient.invalidateQueries({ queryKey: ['companies'] });
      alert('Company deleted successfully.');
      navigate('/companies');
    },
    onError: (error: any) => {
      alert(`Failed to delete company: ${error.message}`);
    }
  });

  const handleDelete = () => {
    if (confirm('Are you absolutely sure you want to delete this company? This action cannot be undone.')) {
      deleteMutation.mutate();
    }
  };

  const handleLogoChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0] && !isNewCompany) {
      const file = e.target.files[0];
      try {
        const updated = await companiesApi.uploadLogo(activeCompany!.id, file);
        setActiveCompany(updated);
        queryClient.invalidateQueries({ queryKey: ['companies'] });
        alert('Logo uploaded successfully.');
      } catch (err: any) {
        alert(`Failed to upload logo: ${err.message}`);
      }
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
    setIsDirty(true);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    saveMutation.mutate(formData);
  };

  return (
    <div className="max-w-5xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Company Setup</h1>
          <p className="text-sm text-gray-500 mt-1">Manage your company profile, currency, and document settings.</p>
        </div>
        <div className="flex space-x-4">
          {!isNewCompany && (
            <Button 
              onClick={handleDelete} 
              variant="destructive"
              className="flex items-center space-x-2 bg-red-600 hover:bg-red-700 text-white"
            >
              <span>Delete Company</span>
            </Button>
          )}
          <Button 
            onClick={handleSubmit} 
            disabled={!isDirty || saveMutation.isPending}
            className="flex items-center space-x-2"
          >
            <Save className="h-4 w-4" />
            <span>{saveMutation.isPending ? 'Saving...' : 'Save Changes'}</span>
          </Button>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-8">
        
        {/* Basic Information */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4 border-b pb-2">Basic Information</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700">Company Name *</label>
              <input type="text" name="name" required value={formData.name || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Legal Name</label>
              <input type="text" name="legal_name" value={formData.legal_name || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Business Type</label>
              <input type="text" name="business_type" value={formData.business_type || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Industry</label>
              <input type="text" name="industry" value={formData.industry || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
          </div>
          
          <div className="mt-6 border-t pt-4">
            <label className="block text-sm font-medium text-gray-700 mb-2">Company Logo</label>
            <div className="flex items-center space-x-4">
              <div className="h-20 w-20 bg-gray-100 rounded border border-gray-300 flex items-center justify-center overflow-hidden">
                {logoUrl ? (
                  <img src={logoUrl} alt="Company Logo" className="w-full h-full object-contain" />
                ) : activeCompany?.logo_path ? (
                  <span className="text-xs text-gray-500 text-center px-1">Loading...</span>
                ) : (
                  <span className="text-xs text-gray-500">No Logo</span>
                )}
              </div>
              <div>
                <input 
                  type="file" 
                  ref={fileInputRef} 
                  onChange={handleLogoChange} 
                  accept="image/*" 
                  className="hidden" 
                />
                <Button 
                  type="button" 
                  variant="outline" 
                  onClick={() => fileInputRef.current?.click()}
                  disabled={isNewCompany}
                  className="text-sm"
                >
                  {isNewCompany ? 'Save company first' : 'Upload Logo'}
                </Button>
                <p className="text-xs text-gray-500 mt-1">Recommended: 200x200px PNG or JPG.</p>
              </div>
            </div>
          </div>
        </div>

        {/* Address */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4 border-b pb-2">Address</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700">Address Line 1</label>
              <input type="text" name="address_line1" value={formData.address_line1 || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700">Address Line 2</label>
              <input type="text" name="address_line2" value={formData.address_line2 || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">City</label>
              <input type="text" name="city" value={formData.city || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">State</label>
              <input type="text" name="state" value={formData.state || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Postal / ZIP Code</label>
              <input type="text" name="pincode" value={formData.pincode || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Country</label>
              <input type="text" name="country" value={formData.country || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
          </div>
        </div>

        {/* Contact */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4 border-b pb-2">Contact</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700">Phone</label>
              <input type="text" name="phone" value={formData.phone || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Email</label>
              <input type="email" name="email" value={formData.email || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700">Website</label>
              <input type="url" name="website" value={formData.website || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
          </div>
        </div>

        {/* Tax & Legal */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4 border-b pb-2">Tax & Legal</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700">GSTIN / Tax ID</label>
              <input type="text" name="gstin" value={formData.gstin || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">PAN</label>
              <input type="text" name="pan" value={formData.pan || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">CIN (Corporate ID)</label>
              <input type="text" name="cin" value={formData.cin || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
          </div>
        </div>

        {/* Financial */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4 border-b pb-2">Financial Settings</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700">Currency Code</label>
              <input type="text" name="currency" required value={formData.currency || ''} onChange={handleChange} placeholder="e.g. INR, USD, EUR" className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Currency Symbol</label>
              <input type="text" name="currency_symbol" required value={formData.currency_symbol || ''} onChange={handleChange} placeholder="e.g. ₹, $, €" className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Financial Year Start</label>
              <input type="text" name="financial_year_start" value={formData.financial_year_start || ''} onChange={handleChange} placeholder="e.g. April" className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
          </div>
        </div>

        {/* Bank Details */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4 border-b pb-2">Bank Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700">Bank Name</label>
              <input type="text" name="bank_name" value={formData.bank_name || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Branch</label>
              <input type="text" name="bank_branch" value={formData.bank_branch || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Account Number</label>
              <input type="text" name="account_number" value={formData.account_number || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">IFSC / Routing Code</label>
              <input type="text" name="ifsc_code" value={formData.ifsc_code || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">UPI ID</label>
              <input type="text" name="upi_id" value={formData.upi_id || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
            </div>
          </div>
        </div>

        {/* Document Numbering */}
        <div className="bg-white shadow rounded-lg p-6 mb-12">
          <h2 className="text-lg font-medium text-gray-900 mb-4 border-b pb-2">Document Numbering</h2>
          <div className="bg-blue-50 border-l-4 border-blue-400 p-4 mb-6">
            <div className="flex">
              <div className="flex-shrink-0">
                <AlertCircle className="h-5 w-5 text-blue-400" />
              </div>
              <div className="ml-3">
                <p className="text-sm text-blue-700">
                  Changing prefixes will only affect newly created documents. Existing document numbers will remain unchanged.
                </p>
              </div>
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700">Invoice Prefix *</label>
              <input type="text" name="invoice_prefix" required value={formData.invoice_prefix || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
              <p className="mt-1 text-xs text-gray-500">Preview: {formData.invoice_prefix || 'INV'}/{new Date().getFullYear()}/0001</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Quotation Prefix *</label>
              <input type="text" name="quotation_prefix" required value={formData.quotation_prefix || ''} onChange={handleChange} className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border" />
              <p className="mt-1 text-xs text-gray-500">Preview: {formData.quotation_prefix || 'QTN'}/{new Date().getFullYear()}/0001</p>
            </div>
          </div>
        </div>

      </form>
    </div>
  );
}
