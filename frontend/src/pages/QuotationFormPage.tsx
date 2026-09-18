import { useState, useMemo, useCallback, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, Plus, Save } from 'lucide-react';
import { createQuotation, getQuotation, updateQuotation, previewQuotation } from '@/api/quotations';
import { customerApi } from '@/api/customers';
import { productApi } from '@/api/products';
import { serviceApi } from '@/api/services';
import { useCompanyStore } from '@/stores/companyStore';
import { Button } from '@/components/ui/button';
import type { QuotationCreate, QuotationUpdate, QuotationItemCreate } from '@/types/quotation';
import { DocumentType, QuotationStatus } from '@/types/quotation';
import type { MasterItem } from '@/components/billing/types';
import { BillingGridRow } from '@/components/billing/BillingGridRow';

export default function QuotationFormPage() {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  const isEdit = Boolean(id);
  const queryClient = useQueryClient();
  const { activeCompany } = useCompanyStore();

  const [customerId, setCustomerId] = useState('');
  const [documentDate, setDocumentDate] = useState(() => new Date().toISOString().split('T')[0]);
  const [validUntil, setValidUntil] = useState('');
  const [status, setStatus] = useState<QuotationStatus>(QuotationStatus.DRAFT);
  const [notes, setNotes] = useState('');
  const [termsAndConditions, setTermsAndConditions] = useState('');
  const [projectId, setProjectId] = useState('');
  const [items, setItems] = useState<QuotationItemCreate[]>([
    { description: '', quantity: 1, unit: 'Nos', unit_price: 0, tax_rate: 18 }
  ]);
  
  // Track which row should receive focus when newly created
  const [focusNewRowIndex, setFocusNewRowIndex] = useState<number | null>(0);

  // Fetch quotation if editing
  const { data: existingQuotation, isLoading: quotationLoading } = useQuery({
    queryKey: ['quotation', id],
    queryFn: () => getQuotation(id as string),
    enabled: isEdit,
  });

  // Populate form when existing quotation is loaded
  useEffect(() => {
    if (existingQuotation) {
      setCustomerId(existingQuotation.customer_id);
      if (existingQuotation.document_date) setDocumentDate(existingQuotation.document_date);
      if (existingQuotation.valid_until) setValidUntil(existingQuotation.valid_until);
      if (existingQuotation.status) setStatus(existingQuotation.status);
      setNotes(existingQuotation.notes || '');
      setTermsAndConditions(existingQuotation.terms_and_conditions || '');
      setProjectId(existingQuotation.project_id || '');
      
      const loadedItems: QuotationItemCreate[] = [];
      existingQuotation.rooms?.forEach(room => {
        room.line_items.forEach(item => {
          loadedItems.push({
            description: item.description,
            quantity: item.quantity,
            unit: item.unit,
            unit_price: item.unit_price,
            tax_rate: item.tax_rate,
            product_id: item.product_id,
            service_id: item.service_id,
          });
        });
      });
      
      if (loadedItems.length > 0) {
        setItems(loadedItems);
        setFocusNewRowIndex(null); // Don't focus row on load
      }
    }
  }, [existingQuotation]);

  const isConverted = existingQuotation?.status === QuotationStatus.CONVERTED_TO_INVOICE;

  // Fetch lookups
  const { data: customersData, isLoading: customersLoading } = useQuery({
    queryKey: ['customers', activeCompany?.id],
    queryFn: () => customerApi.getAll({ page: 1, per_page: 100 }),
    enabled: !!activeCompany?.id,
  });

  const { data: productsData, isLoading: productsLoading } = useQuery({
    queryKey: ['products', activeCompany?.id],
    queryFn: () => productApi.getAll({ page: 1, per_page: 500 }),
    enabled: !!activeCompany?.id,
  });

  const { data: servicesData, isLoading: servicesLoading } = useQuery({
    queryKey: ['services', activeCompany?.id],
    queryFn: () => serviceApi.getAll({ page: 1, per_page: 500 }),
    enabled: !!activeCompany?.id,
  });

  const createMutation = useMutation({
    mutationFn: createQuotation,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['quotations', activeCompany?.id] });
      navigate(`/app/quotations/${data.id}`);
    },
  });

  const updateMutation = useMutation({
    mutationFn: (payload: QuotationUpdate) => updateQuotation(id as string, payload),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['quotation', id] });
      queryClient.invalidateQueries({ queryKey: ['quotations', activeCompany?.id] });
      navigate(`/app/quotations/${data.id}`);
    },
  });

  const [previewData, setPreviewData] = useState<any | null>(null);
  const [isPreviewLoading, setIsPreviewLoading] = useState(false);

  const previewMutation = useMutation({
    mutationFn: previewQuotation,
    onSuccess: (data) => {
      setPreviewData(data);
      setIsPreviewLoading(false);
    },
    onError: () => {
      setIsPreviewLoading(false);
    }
  });

  const isSaving = createMutation.isPending || updateMutation.isPending;

  // Combine products and services into a unified list
  const masterItems = useMemo<MasterItem[]>(() => {
    const list: MasterItem[] = [];
    
    if (productsData?.items) {
      productsData.items.forEach(p => {
        list.push({
          id: `prod_${p.id}`,
          type: 'PRODUCT',
          name: p.name,
          unit: p.unit_of_measure || 'Nos',
          price: p.selling_price || 0,
          tax_rate: p.tax_rate || 18,
          product_id: p.id,
          hsn_code: p.hsn_code,
          sku: p.sku,
          current_stock: p.current_stock,
        });
      });
    }

    if (servicesData?.items) {
      servicesData.items.forEach(s => {
        list.push({
          id: `srv_${s.id}`,
          type: 'SERVICE',
          name: s.name,
          unit: s.unit_of_measure || 'Nos',
          price: s.selling_price || 0,
          tax_rate: s.tax_rate || 18,
          service_id: s.id,
          hsn_code: s.sac_code,
        });
      });
    }

    // Sort alphabetically by name
    return list.sort((a, b) => a.name.localeCompare(b.name));
  }, [productsData, servicesData]);

  const handleAddItem = useCallback(() => {
    setItems(prev => {
      const nextIndex = prev.length;
      setFocusNewRowIndex(nextIndex);
      return [...prev, { description: '', quantity: 1, unit: 'Nos', unit_price: 0, tax_rate: 18 }];
    });
  }, []);

  const handleRemoveItem = useCallback((index: number) => {
    setItems(prev => {
      const newItems = prev.filter((_, i) => i !== index);
      // Ensure at least one row exists
      if (newItems.length === 0) {
        setFocusNewRowIndex(0);
        return [{ description: '', quantity: 1, unit: 'Nos', unit_price: 0, tax_rate: 18 }];
      }
      return newItems;
    });
  }, []);

  const updateItem = useCallback((index: number, field: keyof QuotationItemCreate, value: any) => {
    setItems(prev => {
      const newItems = [...prev];
      newItems[index] = { ...newItems[index], [field]: value };
      return newItems;
    });
  }, []);

  const handleRowEnd = useCallback((index: number) => {
    if (index === items.length - 1) {
      // If we're on the last row, add a new one
      handleAddItem();
    } else {
      // Otherwise move to the first field of the next row (handled via focus logic or custom event if needed)
      // For simplicity, we just add a new row if Enter is pressed at the end of *any* row to emulate quick entry
      handleAddItem();
    }
  }, [items.length, handleAddItem]);

  const handleMoveVertical = useCallback((index: number, direction: 'UP' | 'DOWN', field: string) => {
    const targetIndex = direction === 'UP' ? index - 1 : index + 1;
    if (targetIndex >= 0 && targetIndex < items.length) {
      // We need to focus the same field in the target row.
      // We can achieve this by rendering an ID on the inputs or passing a focus command.
      // For a robust React approach without ids, we rely on the row component managing its own refs,
      // but crossing row boundaries requires finding the DOM node.
      // We'll use a data attribute to find the input in the DOM.
      const rowTr = document.querySelectorAll('tr.billing-row')[targetIndex];
      if (rowTr) {
        const input = rowTr.querySelector(`[data-field="${field}"]`) as HTMLInputElement;
        input?.focus();
      }
    }
  }, [items.length]);

  const getPayload = (): any => {
    if (!customerId) return null;
    const validItems = items.filter(item => item.description.trim() !== '' || item.product_id || item.service_id);
    if (validItems.length === 0) return null;
    
    return {
      customer_id: customerId,
      document_type: DocumentType.QUOTATION,
      document_date: documentDate,
      valid_until: validUntil || undefined,
      notes,
      terms_and_conditions: termsAndConditions,
      project_id: projectId || undefined,
      items: validItems.map(item => ({
        product_id: item.product_id,
        service_id: item.service_id,
        description: item.description,
        quantity: Number(item.quantity) || 1,
        unit: item.unit || 'Nos',
        unit_price: Number(item.unit_price) || 0,
        unit_cost: Number(item.unit_cost) || 0,
        markup_percentage: Number(item.markup_percentage) || 0,
        tax_rate: Number(item.tax_rate) || 0,
      }))
    };
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!customerId) {
      alert("Please select a customer");
      return;
    }
    const validItems = items.filter(item => item.description.trim() !== '' || item.product_id || item.service_id);
    if (validItems.length === 0) {
      alert("Please add at least one valid item");
      return;
    }
    const payload = getPayload();
    if (!payload) return;

    if (isEdit) {
      payload.status = status;
      updateMutation.mutate(payload as QuotationUpdate);
    } else {
      createMutation.mutate(payload as QuotationCreate);
    }
  };


  // Debounce API calls for preview JSON
  useEffect(() => {
    const payload = getPayload();
    if (payload && payload.customer_id && payload.items.length > 0) {
      setIsPreviewLoading(true);
      const timeoutId = setTimeout(() => {
        previewMutation.mutate(payload as QuotationCreate);
      }, 500);
      return () => clearTimeout(timeoutId);
    } else {
      setPreviewData(null);
      setIsPreviewLoading(false);
    }
  }, [customerId, documentDate, items]);

  const selectedCustomer = useMemo(() => {
    return customersData?.items.find(c => c.id === customerId);
  }, [customersData, customerId]);

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-24">
      {/* Header */}
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <Button variant="outline" size="icon" onClick={() => navigate('/app/quotations')} className="bg-white dark:bg-[#111827]">
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
              {isEdit ? 'Edit Quotation' : 'New Quotation'}
            </h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              {isEdit ? 'Update existing quotation' : 'Create a professional quotation or estimate'}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button 
            disabled
            title="Quotation PDF preview temporarily unavailable (template rebuild in progress)"
            variant="outline"
            className="bg-white dark:bg-[#111827] text-gray-400 dark:text-gray-500 cursor-not-allowed"
          >
            Preview Quotation
          </Button>
          <Button 
            onClick={handleSubmit} 
            disabled={isSaving || isConverted} 
            className="bg-blue-600 hover:bg-blue-700"
          >
            <Save className="h-4 w-4 mr-2" />
            {isSaving ? 'Saving...' : (isEdit ? 'Update Quotation' : 'Save Quotation')}
          </Button>
        </div>
      </div>

      {(customersLoading || productsLoading || servicesLoading || quotationLoading) && (
        <div className="bg-blue-50 text-blue-700 p-3 rounded-md text-sm animate-pulse">
          Loading...
        </div>
      )}

      {isConverted && (
        <div className="bg-orange-50 text-orange-800 p-4 rounded-md text-sm font-medium border border-orange-200">
          This quotation has been converted to an invoice and can no longer be edited.
        </div>
      )}

      {/* Main Grid Area */}
      <div className={`bg-white dark:bg-[#111827] rounded-lg shadow-sm border border-slate-200 dark:border-slate-800 overflow-hidden flex flex-col ${isConverted ? 'opacity-70 pointer-events-none' : ''}`}>
        {/* Customer & Header Info */}
        <div className="p-4 border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/50/50">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
            <div className="col-span-1">
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-1">Customer *</label>
              <select
                className="w-full border-slate-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm p-2 border bg-white dark:bg-[#111827]"
                value={customerId}
                onChange={(e) => setCustomerId(e.target.value)}
                required
              >
                <option value="">Select a customer...</option>
                {customersData?.items.map(customer => (
                  <option key={customer.id} value={customer.id}>{customer.name}</option>
                ))}
              </select>
              {selectedCustomer && (
                <div className="mt-2 text-xs text-slate-500 dark:text-slate-400 bg-white dark:bg-[#111827] p-2 rounded border border-slate-100">
                  <div className="font-medium text-slate-700 dark:text-slate-300">{selectedCustomer.name}</div>
                  {selectedCustomer.customer_code && <div>Code: {selectedCustomer.customer_code}</div>}
                  {selectedCustomer.gstin && (
                    <div className="mt-1">
                      GSTIN: <span className="font-medium text-slate-700 dark:text-slate-300">{selectedCustomer.gstin}</span>
                    </div>
                  )}
                  {!selectedCustomer.gstin && (
                    <div className="mt-1">
                      GSTIN: Not available
                    </div>
                  )}
                </div>
              )}
            </div>

            <div className="col-span-1">
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-1">Quotation Date *</label>
              <input
                type="date"
                className="w-full border-slate-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm p-2 border bg-white dark:bg-[#111827]"
                value={documentDate}
                onChange={(e) => setDocumentDate(e.target.value)}
                required
              />
            </div>

            <div className="col-span-1">
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-1">Valid Until</label>
              <input
                type="date"
                className="w-full border-slate-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm p-2 border bg-white dark:bg-[#111827]"
                value={validUntil}
                onChange={(e) => setValidUntil(e.target.value)}
              />
            </div>

            <div className="col-span-1">
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-1">Status</label>
              <select
                className="w-full border-slate-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm p-2 border bg-white dark:bg-[#111827]"
                value={status}
                onChange={(e) => setStatus(e.target.value as QuotationStatus)}
                disabled={!isEdit}
              >
                {Object.values(QuotationStatus).map(s => (
                  <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1).replace(/_/g, ' ')}</option>
                ))}
              </select>
            </div>

            <div className="col-span-1">
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-1">Project ID</label>
              <input
                type="text"
                className="w-full border-slate-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm p-2 border bg-white dark:bg-[#111827]"
                value={projectId}
                onChange={(e) => setProjectId(e.target.value)}
                placeholder="Project reference"
              />
            </div>
          </div>
        </div>

        {/* ERP Billing Grid */}
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse min-w-[800px]">
            <thead>
              <tr className="bg-slate-900 text-white text-sm">
                <th className="px-2 py-2 font-medium w-10 text-center rounded-tl-sm">#</th>
                <th className="px-2 py-2 font-medium">Description / Product</th>
                <th className="px-2 py-2 font-medium w-24 text-right">Qty</th>
                <th className="px-2 py-2 font-medium w-20">UOM</th>
                <th className="px-2 py-2 font-medium w-24">HSN/SAC</th>
                <th className="px-2 py-2 font-medium w-32 text-right">Rate</th>
                <th className="px-2 py-2 font-medium w-20 text-right">GST %</th>
                <th className="px-4 py-2 font-medium w-32 text-right">Total</th>
                <th className="px-2 py-2 font-medium w-10 rounded-tr-sm"></th>
              </tr>
            </thead>
            <tbody>
              {items.map((item, index) => (
                <BillingGridRow
                  key={index}
                  index={index}
                  item={item}
                  masterItems={masterItems}
                  onChange={updateItem}
                  onRemove={handleRemoveItem}
                  onRowEnd={handleRowEnd}
                  onMoveVertical={handleMoveVertical}
                  isNew={focusNewRowIndex === index}
                  onNewFocusComplete={() => setFocusNewRowIndex(null)}
                />
              ))}
            </tbody>
          </table>
        </div>
        
        {/* Notes & Terms Section */}
        <div className="p-4 border-t border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-2">Notes</label>
            <textarea
              className="w-full border-slate-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm p-3 border bg-white dark:bg-[#111827] resize-y"
              rows={3}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Additional notes..."
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-2">Terms and Conditions</label>
            <textarea
              className="w-full border-slate-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm p-3 border bg-white dark:bg-[#111827] resize-y"
              rows={3}
              value={termsAndConditions}
              onChange={(e) => setTermsAndConditions(e.target.value)}
              placeholder="Terms and conditions..."
            />
          </div>
        </div>

        {/* Grid Footer Actions & Totals */}
        <div className="bg-slate-50 dark:bg-slate-800/50 border-t border-slate-200 dark:border-slate-800 p-4 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <Button 
            type="button" 
            variant="outline" 
            size="sm" 
            onClick={handleAddItem}
            className="text-blue-600 border-blue-200 hover:bg-blue-50 bg-white dark:bg-[#111827]"
          >
            <Plus className="h-4 w-4 mr-1" />
            Add Line
          </Button>

          <div className="w-full md:w-1/3 bg-white dark:bg-[#111827] rounded-md border border-slate-200 dark:border-slate-800 p-4 shadow-sm relative">
            {isPreviewLoading && (
              <div className="absolute inset-0 bg-white dark:bg-[#111827]/50 flex items-center justify-center rounded-lg z-10">
                <div className="text-sm text-slate-500 dark:text-slate-400 font-medium">Calculating...</div>
              </div>
            )}
            <div className="space-y-1 text-sm min-w-[200px]">
              <div className="flex justify-between text-slate-500 dark:text-slate-400">
                <span>Subtotal</span>
                <span className="font-mono font-medium">₹{(previewData?.subtotal || 0).toFixed(2)}</span>
              </div>
              
              {(previewData?.discount_amount || 0) > 0 && (
                <div className="flex justify-between text-slate-500 dark:text-slate-400 text-red-500">
                  <span>Discount</span>
                  <span className="font-mono font-medium">-₹{(previewData?.discount_amount || 0).toFixed(2)}</span>
                </div>
              )}

              <div className="flex justify-between text-slate-500 dark:text-slate-400">
                <span>Taxable Amount</span>
                <span className="font-mono font-medium">
                  ₹{((previewData?.subtotal || 0) - (previewData?.discount_amount || 0)).toFixed(2)}
                </span>
              </div>
              
              {(previewData?.cgst_total || 0) > 0 && (
                <div className="flex justify-between text-slate-500 dark:text-slate-400">
                  <span>CGST</span>
                  <span className="font-mono font-medium">₹{(previewData?.cgst_total || 0).toFixed(2)}</span>
                </div>
              )}
              {(previewData?.sgst_total || 0) > 0 && (
                <div className="flex justify-between text-slate-500 dark:text-slate-400">
                  <span>SGST</span>
                  <span className="font-mono font-medium">₹{(previewData?.sgst_total || 0).toFixed(2)}</span>
                </div>
              )}
              {(previewData?.igst_total || 0) > 0 && (
                <div className="flex justify-between text-slate-500 dark:text-slate-400">
                  <span>IGST</span>
                  <span className="font-mono font-medium">₹{(previewData?.igst_total || 0).toFixed(2)}</span>
                </div>
              )}
              
              <div className="flex justify-between text-slate-500 dark:text-slate-400">
                <span>Round Off</span>
                <span className="font-mono font-medium">₹{(previewData?.round_off || 0).toFixed(2)}</span>
              </div>
              
              <div className="pt-2 mt-2 border-t border-slate-100 flex justify-between font-bold text-slate-900 dark:text-white text-lg">
                <span>Total</span>
                <span className="font-mono">₹{(previewData?.grand_total || 0).toFixed(2)}</span>
              </div>
              
              <div className="text-xs text-slate-500 dark:text-slate-400 pt-1 capitalize text-right">
                {previewData?.amount_in_words}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
