import { useState, useMemo, useCallback, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, Plus, Save } from 'lucide-react';
import { createInvoice, getInvoice, updateInvoice, previewInvoice } from '@/api/invoices';
import { customerApi } from '@/api/customers';
import { productApi } from '@/api/products';
import { serviceApi } from '@/api/services';
import { useCompanyStore } from '@/stores/companyStore';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import type { InvoiceCreate, InvoiceUpdate, InvoiceDetailResponse } from '@/types/invoice';
import { InvoiceType, InvoiceStatus, PaymentMethod } from '@/types/invoice';
import type { MasterItem } from '@/components/billing/types';
import { BillingGridRow } from '@/components/billing/BillingGridRow';
import { format } from 'date-fns';

export default function InvoiceFormPage() {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  const isEdit = Boolean(id);
  const queryClient = useQueryClient();
  const { activeCompany } = useCompanyStore();

  // Header State
  const [customerId, setCustomerId] = useState('');
  const [invoiceDate, setInvoiceDate] = useState(() => format(new Date(), 'yyyy-MM-dd'));
  const [dueDate, setDueDate] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 30);
    return format(d, 'yyyy-MM-dd');
  });
  const [invoiceType, setInvoiceType] = useState<InvoiceType>(InvoiceType.TAX_INVOICE);
  
  // Details State
  const [notes, setNotes] = useState('');
  const [termsAndConditions, setTermsAndConditions] = useState('');
  const [referenceNumber, setReferenceNumber] = useState('');
  const [salesperson, setSalesperson] = useState('');
  const [ewayBillNumber, setEwayBillNumber] = useState('');
  const [ewayBillDate, setEwayBillDate] = useState('');
  const [projectId, setProjectId] = useState('');

  // Payment State (Creation only or display)
  const [paymentTerms, setPaymentTerms] = useState('Net 30');
  const [amountPaid, setAmountPaid] = useState<string>('0');
  const [paymentMethod, setPaymentMethod] = useState<PaymentMethod>(PaymentMethod.BANK_TRANSFER);
  const [paymentDate, setPaymentDate] = useState(() => format(new Date(), 'yyyy-MM-dd'));
  const [paymentReference, setPaymentReference] = useState('');
  
  // Status (Read-only usually, or editable on update)
  const [status, setStatus] = useState<InvoiceStatus>(InvoiceStatus.DRAFT);

  const [items, setItems] = useState<any[]>([
    { description: '', quantity: 1, unit: 'Nos', unit_price: 0, tax_rate: 18 }
  ]);
  
  const [focusNewRowIndex, setFocusNewRowIndex] = useState<number | null>(0);

  // Fetch invoice if editing
  const { data: existingInvoice, isLoading: invoiceLoading } = useQuery({
    queryKey: ['invoice', id],
    queryFn: () => getInvoice(id as string),
    enabled: isEdit,
  });

  // Populate form when existing invoice is loaded
  useEffect(() => {
    if (existingInvoice) {
      setCustomerId(existingInvoice.customer_id);
      if (existingInvoice.invoice_date) setInvoiceDate(existingInvoice.invoice_date);
      if (existingInvoice.due_date) setDueDate(existingInvoice.due_date);
      if (existingInvoice.invoice_type) setInvoiceType(existingInvoice.invoice_type);
      if (existingInvoice.status) setStatus(existingInvoice.status);
      
      setNotes(existingInvoice.notes || '');
      setTermsAndConditions(existingInvoice.terms_and_conditions || '');
      setReferenceNumber(existingInvoice.reference_number || '');
      setSalesperson(existingInvoice.salesperson || '');
      setEwayBillNumber(existingInvoice.eway_bill_number || '');
      setEwayBillDate(existingInvoice.eway_bill_date || '');
      setProjectId(existingInvoice.project_id || '');
      setPaymentTerms(existingInvoice.payment_terms || 'Net 30');
      
      // Load payment details from latest payment if any
      if (existingInvoice.payments && existingInvoice.payments.length > 0) {
        const lastPayment = existingInvoice.payments[existingInvoice.payments.length - 1];
        if (lastPayment.payment_method) setPaymentMethod(lastPayment.payment_method);
        if (lastPayment.reference_number) setPaymentReference(lastPayment.reference_number);
        if (lastPayment.payment_date) setPaymentDate(lastPayment.payment_date);
      }

      setAmountPaid(existingInvoice.amount_paid?.toString() || '0');
      
      const loadedItems: any[] = existingInvoice.items.map(item => ({
        description: item.description,
        quantity: item.quantity,
        unit: item.unit,
        unit_price: item.rate,
        tax_rate: item.tax_rate,
        product_id: item.product_id,
        service_id: item.service_id,
        hsn_code: item.hsn_code,
        sac_code: item.sac_code
      }));
      
      if (loadedItems.length > 0) {
        setItems(loadedItems);
        setFocusNewRowIndex(null);
      }
    }
  }, [existingInvoice]);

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
    mutationFn: createInvoice,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['invoices', activeCompany?.id] });
      navigate('/app/invoices');
    },
    onError: (error: any) => {
      const detail = error.response?.data?.detail;
      const msg = typeof detail === 'string' ? detail : (detail?.[0]?.msg || error.message || "Failed to create invoice");
      alert("Error saving invoice: " + msg);
    }
  });

  const updateMutation = useMutation({
    mutationFn: (payload: InvoiceUpdate) => updateInvoice(id as string, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['invoice', id] });
      queryClient.invalidateQueries({ queryKey: ['invoices', activeCompany?.id] });
      navigate('/app/invoices');
    },
    onError: (error: any) => {
      const detail = error.response?.data?.detail;
      const msg = typeof detail === 'string' ? detail : (detail?.[0]?.msg || error.message || "Failed to update invoice");
      alert("Error updating invoice: " + msg);
    }
  });

  const [previewData, setPreviewData] = useState<InvoiceDetailResponse | null>(null);
  const [isPreviewLoading, setIsPreviewLoading] = useState(false);

  const previewMutation = useMutation({
    mutationFn: previewInvoice,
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
      if (newItems.length === 0) {
        setFocusNewRowIndex(0);
        return [{ description: '', quantity: 1, unit: 'Nos', unit_price: 0, tax_rate: 18 }];
      }
      return newItems;
    });
  }, []);

  const updateItem = useCallback((index: number, field: any, value: any) => {
    setItems(prev => {
      const newItems = [...prev];
      newItems[index] = { ...newItems[index], [field]: value };
      return newItems;
    });
  }, []);

  const handleRowEnd = useCallback((index: number) => {
    if (index === items.length - 1) {
      handleAddItem();
    } else {
      handleAddItem();
    }
  }, [items.length, handleAddItem]);

  const handleMoveVertical = useCallback((index: number, direction: 'UP' | 'DOWN', field: string) => {
    const targetIndex = direction === 'UP' ? index - 1 : index + 1;
    if (targetIndex >= 0 && targetIndex < items.length) {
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
      invoice_type: invoiceType,
      invoice_date: invoiceDate,
      due_date: dueDate || null,
      notes,
      terms_and_conditions: termsAndConditions,
      reference_number: referenceNumber,
      salesperson,
      eway_bill_number: ewayBillNumber,
      eway_bill_date: ewayBillDate || null,
      project_id: projectId || null,
      payment_terms: paymentTerms,
      items: validItems.map(item => ({
        product_id: item.product_id || undefined,
        service_id: item.service_id || undefined,
        description: item.description.trim() || 'Item',
        quantity: Number(item.quantity) || 1,
        unit: item.unit || 'Nos',
        rate: Number(item.unit_price) || 0,
        tax_rate: Number(item.tax_rate) || 0,
        hsn_code: item.hsn_code || undefined,
        sac_code: item.sac_code || undefined,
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

    if (!isEdit) {
      // In create mode, send inline payment data if any amount is paid
      const paid = parseFloat(amountPaid);
      if (paid > 0) {
        payload.amount_paid = paid;
        payload.payment_method = paymentMethod;
        payload.payment_date = paymentDate;
        payload.payment_reference_number = paymentReference;
      }
      createMutation.mutate(payload as InvoiceCreate);
    } else {
      // Edit mode
      updateMutation.mutate(payload as InvoiceUpdate);
    }
  };


  // Debounce API calls for preview JSON
  useEffect(() => {
    const payload = getPayload();
    if (payload && payload.customer_id && payload.items.length > 0) {
      setIsPreviewLoading(true);
      const timeoutId = setTimeout(() => {
        previewMutation.mutate(payload as InvoiceCreate);
      }, 500);
      return () => clearTimeout(timeoutId);
    } else {
      setPreviewData(null);
      setIsPreviewLoading(false);
    }
  }, [customerId, invoiceDate, items, invoiceType]);

  const selectedCustomer = useMemo(() => {
    return customersData?.items.find(c => c.id === customerId);
  }, [customersData, customerId]);

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-24">
      {/* Header */}
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <Button variant="outline" size="icon" onClick={() => navigate('/app/invoices')} className="bg-white dark:bg-[#111827]">
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
              {isEdit ? 'Edit Invoice' : 'New Invoice'}
            </h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              {isEdit ? 'Update existing invoice details' : 'Create a new sales invoice'}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button 
            disabled
            title="Invoice PDF preview temporarily unavailable (template rebuild in progress)"
            variant="outline"
            className="bg-white dark:bg-[#111827] text-gray-400 dark:text-gray-500 cursor-not-allowed"
          >
            Preview Invoice
          </Button>
          <Button 
            onClick={handleSubmit} 
            disabled={isSaving || (isEdit && status === InvoiceStatus.CANCELLED)} 
            className="bg-blue-600 hover:bg-blue-700"
          >
            <Save className="h-4 w-4 mr-2" />
            {isSaving ? 'Saving...' : (isEdit ? 'Update Invoice' : 'Save Invoice')}
          </Button>
        </div>
      </div>

      {(customersLoading || productsLoading || servicesLoading || invoiceLoading) && (
        <div className="bg-blue-50 text-blue-700 p-3 rounded-md text-sm animate-pulse">
          Loading...
        </div>
      )}

      {isEdit && status === InvoiceStatus.CANCELLED && (
        <div className="bg-red-50 text-red-800 p-4 rounded-md text-sm font-medium border border-red-200">
          This invoice is cancelled and cannot be edited.
        </div>
      )}

      {/* Main Grid Area */}
      <div className={`bg-white dark:bg-[#111827] rounded-lg shadow-sm border border-slate-200 dark:border-slate-800 overflow-hidden flex flex-col ${(isEdit && status === InvoiceStatus.CANCELLED) ? 'opacity-70 pointer-events-none' : ''}`}>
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
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-1">Invoice Date *</label>
              <input
                type="date"
                className="w-full border-slate-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm p-2 border bg-white dark:bg-[#111827]"
                value={invoiceDate}
                onChange={(e) => {
                  setInvoiceDate(e.target.value);
                  // Update due date based on payment terms
                  const days = paymentTerms === 'Net 7' ? 7 : paymentTerms === 'Net 15' ? 15 : paymentTerms === 'Net 30' ? 30 : paymentTerms === 'Net 45' ? 45 : paymentTerms === 'Net 60' ? 60 : 0;
                  const d = new Date(e.target.value);
                  d.setDate(d.getDate() + days);
                  setDueDate(format(d, 'yyyy-MM-dd'));
                }}
                required
              />
            </div>

            <div className="col-span-1">
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-1">Due Date</label>
              <input
                type="date"
                className="w-full border-slate-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm p-2 border bg-white dark:bg-[#111827]"
                value={dueDate}
                onChange={(e) => setDueDate(e.target.value)}
              />
            </div>

            <div className="col-span-1">
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-1">Invoice Type</label>
              <select
                className="w-full border-slate-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm p-2 border bg-white dark:bg-[#111827]"
                value={invoiceType}
                onChange={(e) => setInvoiceType(e.target.value as InvoiceType)}
              >
                {Object.values(InvoiceType).map(s => (
                  <option key={s} value={s}>{s.replace(/_/g, ' ').toUpperCase()}</option>
                ))}
              </select>
            </div>

            <div className="col-span-1">
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-1">Salesperson</label>
              <input
                type="text"
                className="w-full border-slate-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm p-2 border bg-white dark:bg-[#111827]"
                value={salesperson}
                onChange={(e) => setSalesperson(e.target.value)}
                placeholder="Name of salesperson"
              />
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
        
        {/* Notes, Terms & Payment Section */}
        <div className="p-4 border-t border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] grid grid-cols-1 lg:grid-cols-2 gap-8">
          <div className="space-y-4">
            <div>
              <Label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-2">Terms and Conditions</Label>
              <textarea
                className="w-full border-slate-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm p-3 border bg-white dark:bg-[#111827] resize-y"
                rows={2}
                value={termsAndConditions}
                onChange={(e) => setTermsAndConditions(e.target.value)}
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-2">Reference Number</Label>
                <Input
                  value={referenceNumber}
                  onChange={(e) => setReferenceNumber(e.target.value)}
                  placeholder="PO number, etc."
                />
              </div>
              <div>
                <Label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-2">Notes</Label>
                <Input
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-2">E-way Bill Number</Label>
                <Input
                  value={ewayBillNumber}
                  onChange={(e) => setEwayBillNumber(e.target.value)}
                  placeholder="E-way bill number"
                />
              </div>
              <div>
                <Label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider mb-2">E-way Bill Date</Label>
                <Input
                  type="date"
                  value={ewayBillDate}
                  onChange={(e) => setEwayBillDate(e.target.value)}
                />
              </div>
            </div>
            
            {!isEdit && (
              <div className="bg-amber-50/50 p-4 rounded-lg border border-amber-100 mt-6">
                <h3 className="text-sm font-semibold text-amber-900 mb-3">Initial Payment Info</h3>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label className="text-xs text-amber-900">Payment Terms</Label>
                    <select
                      className="w-full border-slate-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm p-2 border bg-white dark:bg-[#111827] mt-1"
                      value={paymentTerms}
                      onChange={(e) => {
                        setPaymentTerms(e.target.value);
                        const days = e.target.value === 'Net 7' ? 7 : e.target.value === 'Net 15' ? 15 : e.target.value === 'Net 30' ? 30 : e.target.value === 'Net 45' ? 45 : e.target.value === 'Net 60' ? 60 : 0;
                        const d = new Date(invoiceDate);
                        d.setDate(d.getDate() + days);
                        setDueDate(format(d, 'yyyy-MM-dd'));
                      }}
                    >
                      <option>Due on Receipt</option>
                      <option>Net 7</option>
                      <option>Net 15</option>
                      <option>Net 30</option>
                      <option>Net 45</option>
                      <option>Net 60</option>
                    </select>
                  </div>
                  <div>
                    <Label className="text-xs text-amber-900">Amount Paid Now</Label>
                    <Input
                      type="number"
                      min="0"
                      className="mt-1 bg-white dark:bg-[#111827]"
                      value={amountPaid}
                      onChange={(e) => setAmountPaid(e.target.value)}
                    />
                  </div>
                  {parseFloat(amountPaid) > 0 && (
                    <>
                      <div>
                        <Label className="text-xs text-amber-900">Payment Method</Label>
                        <select
                          className="w-full border-slate-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm p-2 border bg-white dark:bg-[#111827] mt-1"
                          value={paymentMethod}
                          onChange={(e) => setPaymentMethod(e.target.value as PaymentMethod)}
                        >
                          {Object.values(PaymentMethod).map(method => (
                            <option key={method} value={method}>{method.replace('_', ' ').toUpperCase()}</option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <Label className="text-xs text-amber-900">Reference / UPI</Label>
                        <Input
                          className="mt-1 bg-white dark:bg-[#111827]"
                          value={paymentReference}
                          onChange={(e) => setPaymentReference(e.target.value)}
                        />
                      </div>
                    </>
                  )}
                </div>
              </div>
            )}
          </div>

          <div className="flex flex-col items-end pt-2">
            <Button 
              type="button" 
              variant="outline" 
              size="sm" 
              onClick={handleAddItem}
              className="text-blue-600 border-blue-200 hover:bg-blue-50 bg-white dark:bg-[#111827] mb-6 self-start"
            >
              <Plus className="h-4 w-4 mr-1" />
              Add Line Item
            </Button>

            <div className="w-full md:w-3/4 bg-slate-50 dark:bg-slate-800/50 rounded-lg border border-slate-200 dark:border-slate-800 p-5 shadow-sm relative">
              {isPreviewLoading && (
                <div className="absolute inset-0 bg-white dark:bg-[#111827]/50 flex items-center justify-center rounded-lg z-10">
                  <div className="text-sm text-slate-500 dark:text-slate-400 font-medium">Calculating...</div>
                </div>
              )}
              <div className="space-y-2 text-sm">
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
                
                <div className="pt-3 mt-3 border-t border-slate-200 dark:border-slate-800 flex justify-between font-bold text-slate-900 dark:text-white text-lg">
                  <span>Grand Total</span>
                  <span className="font-mono">₹{(previewData?.grand_total || 0).toFixed(2)}</span>
                </div>

                {previewData?.amount_in_words && (
                  <div className="text-[10px] text-slate-400 mt-1 uppercase">
                    {previewData.amount_in_words}
                  </div>
                )}
                
                <div className="text-xs text-slate-500 dark:text-slate-400 pt-1 capitalize text-right">
                  {previewData?.amount_in_words}
                </div>

                <div className="pt-2 flex justify-between text-slate-500 dark:text-slate-400">
                  <span>Amount Paid</span>
                  <span className="font-mono text-green-600 font-medium">₹{parseFloat(amountPaid || '0').toFixed(2)}</span>
                </div>
                <div className="pt-2 flex justify-between font-bold text-slate-900 dark:text-white">
                  <span>Balance Due</span>
                  <span className={`font-mono ${Math.max((previewData?.grand_total || 0) - parseFloat(amountPaid || '0'), 0) > 0 ? 'text-orange-600' : 'text-green-600'}`}>
                    ₹{Math.max((previewData?.grand_total || 0) - parseFloat(amountPaid || '0'), 0).toFixed(2)}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
