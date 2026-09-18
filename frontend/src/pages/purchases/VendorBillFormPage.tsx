import { useState, useMemo, useCallback, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, Save } from 'lucide-react';
import { vendorBillsApi } from '@/api/vendorBills';
import { vendorApi } from '@/api/vendors';
import { productApi } from '@/api/products';
import { useCompanyStore } from '@/stores/companyStore';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import type { VendorBillCreate, VendorBillUpdate, VendorBillResponse } from '@/types/vendorBill';
import type { MasterItem } from '@/components/billing/types';
import { BillingGridRow } from '@/components/billing/BillingGridRow';
import { format } from 'date-fns';

export default function VendorBillFormPage() {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  const isEdit = Boolean(id);
  const queryClient = useQueryClient();
  const { activeCompany } = useCompanyStore();

  // Header State
  const [vendorId, setVendorId] = useState('');
  const [billNumber, setBillNumber] = useState('');
  const [billDate, setBillDate] = useState(() => format(new Date(), 'yyyy-MM-dd'));
  const [dueDate, setDueDate] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 30);
    return format(d, 'yyyy-MM-dd');
  });
  
  // Details State
  const [referenceNumber, setReferenceNumber] = useState('');
  const [supplierGstin, setSupplierGstin] = useState('');
  const [notes, setNotes] = useState('');
  const [creditAmount, setCreditAmount] = useState('0');
  const [debitAmount, setDebitAmount] = useState('0');

  const [items, setItems] = useState<any[]>([
    { description: '', quantity: 1, unit: 'Nos', unit_price: 0, tax_rate: 18 }
  ]);
  
  const [focusNewRowIndex, setFocusNewRowIndex] = useState<number | null>(0);

  // Fetch bill if editing
  const { data: existingBill, isLoading: billLoading } = useQuery({
    queryKey: ['vendorBill', id],
    queryFn: () => vendorBillsApi.getVendorBill(id as string),
    enabled: isEdit,
  });

  // Populate form when existing bill is loaded
  useEffect(() => {
    if (existingBill) {
      setVendorId(existingBill.vendor_id);
      setBillNumber(existingBill.bill_number);
      if (existingBill.bill_date) setBillDate(existingBill.bill_date);
      if (existingBill.due_date) setDueDate(existingBill.due_date);
      
      setReferenceNumber(existingBill.reference_number || '');
      setSupplierGstin(existingBill.supplier_gstin || '');
      setNotes(existingBill.notes || '');
      setCreditAmount(existingBill.credit_amount?.toString() || '0');
      setDebitAmount(existingBill.debit_amount?.toString() || '0');
      
      const loadedItems: any[] = existingBill.items.map(item => ({
        description: item.description,
        quantity: item.quantity,
        unit: item.uom,
        unit_price: item.purchase_cost,
        tax_rate: item.tax_rate,
        product_id: item.product_id,
      }));
      
      if (loadedItems.length > 0) {
        setItems(loadedItems);
        setFocusNewRowIndex(null);
      }
    }
  }, [existingBill]);

  // Fetch lookups
  const { data: vendorsData } = useQuery({
    queryKey: ['vendors', activeCompany?.id],
    queryFn: () => vendorApi.getAll({ page: 1, per_page: 500 }),
    enabled: !!activeCompany?.id,
  });

  const { data: productsData } = useQuery({
    queryKey: ['products', activeCompany?.id],
    queryFn: () => productApi.getAll({ page: 1, per_page: 500 }),
    enabled: !!activeCompany?.id,
  });

  const createMutation = useMutation({
    mutationFn: vendorBillsApi.createVendorBill,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['vendorBills', activeCompany?.id] });
      navigate('/app/vendor-bills');
    },
    onError: (error: any) => {
      const detail = error.response?.data?.detail;
      const msg = typeof detail === 'string' ? detail : (detail?.[0]?.msg || error.message || "Failed to save bill");
      alert("Error saving vendor bill: " + msg);
    }
  });

  const updateMutation = useMutation({
    mutationFn: (payload: VendorBillUpdate) => vendorBillsApi.updateVendorBill(id as string, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['vendorBill', id] });
      queryClient.invalidateQueries({ queryKey: ['vendorBills', activeCompany?.id] });
      navigate('/app/vendor-bills');
    },
    onError: (error: any) => {
      const detail = error.response?.data?.detail;
      const msg = typeof detail === 'string' ? detail : (detail?.[0]?.msg || error.message || "Failed to update bill");
      alert("Error updating vendor bill: " + msg);
    }
  });

  const [previewData, setPreviewData] = useState<VendorBillResponse | null>(null);
  const [isPreviewLoading, setIsPreviewLoading] = useState(false);

  const previewMutation = useMutation({
    mutationFn: vendorBillsApi.previewVendorBill,
    onSuccess: (data) => {
      setPreviewData(data);
      setIsPreviewLoading(false);
    },
    onError: () => {
      setIsPreviewLoading(false);
    }
  });

  const isSaving = createMutation.isPending || updateMutation.isPending;

  // Combine products for autocomplete
  const masterItems = useMemo<MasterItem[]>(() => {
    const list: MasterItem[] = [];
    if (productsData?.items) {
      productsData.items.forEach(p => {
        list.push({
            id: `prod_${p.id}`,
            type: 'PRODUCT',
            name: p.name,
            unit: p.unit_of_measure || 'Nos',
            price: p.purchase_price || p.selling_price || 0,
            tax_rate: p.tax_rate || 18,
            product_id: p.id,
            hsn_code: p.hsn_code,
            sku: p.sku,
            current_stock: p.current_stock,
          });
      });
    }
    return list;
  }, [productsData]);

  const handleVendorSelect = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const vid = e.target.value;
    setVendorId(vid);
    if (vid) {
      const vendor = vendorsData?.items.find(v => v.id === vid);
      if (vendor && vendor.gstin) {
        setSupplierGstin(vendor.gstin);
      }
    }
  };

  const handleAddRow = useCallback(() => {
    setItems(prev => {
      const nextIndex = prev.length;
      setFocusNewRowIndex(nextIndex);
      return [...prev, { description: '', quantity: 1, unit: 'Nos', unit_price: 0, tax_rate: 18 }];
    });
  }, []);

  const handleRemoveRow = useCallback((index: number) => {
    setItems(prev => {
      const newItems = prev.filter((_, i) => i !== index);
      if (newItems.length === 0) {
        setFocusNewRowIndex(0);
        return [{ description: '', quantity: 1, unit: 'Nos', unit_price: 0, tax_rate: 18 }];
      }
      return newItems;
    });
  }, []);

  const handleItemChange = useCallback((index: number, field: string, value: any) => {
    setItems(prev => {
      const newItems = [...prev];
      newItems[index] = { ...newItems[index], [field]: value };
      return newItems;
    });
  }, []);

  const handleRowEnd = useCallback((index: number) => {
    if (index === items.length - 1) {
      handleAddRow();
    } else {
      handleAddRow();
    }
  }, [items.length, handleAddRow]);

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

  const buildPayload = useCallback((): VendorBillCreate => {
    const validItems = items.filter(i => i.product_id && Number(i.quantity) > 0);
    return {
      vendor_id: vendorId,
      bill_number: billNumber,
      bill_date: billDate,
      due_date: dueDate || undefined,
      reference_number: referenceNumber || undefined,
      supplier_gstin: supplierGstin || undefined,
      notes: notes || undefined,
      credit_amount: parseFloat(creditAmount) || 0,
      debit_amount: parseFloat(debitAmount) || 0,
      payment_status: 'unpaid',
      items: validItems.map(i => ({
        product_id: i.product_id,
        description: i.description?.trim() || undefined,
        quantity: Number(i.quantity) || 1,
        uom: i.unit || 'Nos',
        purchase_cost: Number(i.unit_price) || 0,
        tax_rate: Number(i.tax_rate) || 0,
      }))
    };
  }, [vendorId, billNumber, billDate, dueDate, referenceNumber, supplierGstin, notes, creditAmount, debitAmount, items]);

  useEffect(() => {
    const validItems = items.filter(i => i.product_id && Number(i.quantity) > 0);
    if (!vendorId || !billNumber || validItems.length === 0) {
      setPreviewData(null);
      return;
    }

    const timer = setTimeout(() => {
      setIsPreviewLoading(true);
      previewMutation.mutate(buildPayload());
    }, 400);

    return () => clearTimeout(timer);
  }, [vendorId, billNumber, billDate, creditAmount, debitAmount, items, buildPayload]);

  const handleSave = async () => {
    if (!vendorId) return alert("Please select a vendor.");
    if (!billNumber) return alert("Please enter a bill number.");
    
    const validItems = items.filter(i => i.product_id && i.quantity > 0);
    if (validItems.length === 0) return alert("Please add at least one valid line item.");

    const payload = buildPayload();

    if (isEdit) {
      updateMutation.mutate(payload as VendorBillUpdate);
    } else {
      createMutation.mutate(payload);
    }
  };

  if (isEdit && billLoading) {
    return <div className="p-8 text-center">Loading vendor bill...</div>;
  }

  const formatCurrency = (val?: number) => {
    return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(val || 0);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="icon" onClick={() => navigate('/app/vendor-bills')}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
              {isEdit ? 'Edit Vendor Bill' : 'Create Vendor Bill'}
            </h1>
            <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500 mt-1">Fill in bill details and add items to receive stock.</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <Button variant="outline" onClick={() => navigate('/app/vendor-bills')}>
            Cancel
          </Button>
          <Button onClick={handleSave} disabled={isSaving}>
            <Save className="h-4 w-4 mr-2" />
            {isSaving ? 'Saving...' : 'Save Bill'}
          </Button>
        </div>
      </div>

      <div className="bg-white dark:bg-[#111827] rounded-lg border shadow-sm p-6 space-y-6">
        <h2 className="text-lg font-semibold border-b pb-2">Bill Header</h2>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <div className="space-y-2">
            <Label htmlFor="vendor">Vendor <span className="text-red-500">*</span></Label>
            <select
              id="vendor"
              className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background"
              value={vendorId}
              onChange={handleVendorSelect}
              required
            >
              <option value="">Select Vendor...</option>
              {vendorsData?.items.map(v => (
                <option key={v.id} value={v.id}>{v.name}</option>
              ))}
            </select>
          </div>
          <div className="space-y-2">
            <Label htmlFor="bill_number">Bill Number <span className="text-red-500">*</span></Label>
            <Input
              id="bill_number"
              value={billNumber}
              onChange={(e) => setBillNumber(e.target.value)}
              placeholder="e.g. INV/2026/01"
              required
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="bill_date">Bill Date <span className="text-red-500">*</span></Label>
            <Input
              id="bill_date"
              type="date"
              value={billDate}
              onChange={(e) => setBillDate(e.target.value)}
              required
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="due_date">Due Date</Label>
            <Input
              id="due_date"
              type="date"
              value={dueDate}
              onChange={(e) => setDueDate(e.target.value)}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="supplier_gstin">Supplier GSTIN</Label>
            <Input
              id="supplier_gstin"
              value={supplierGstin}
              onChange={(e) => setSupplierGstin(e.target.value)}
              placeholder="29ABCDE1234F1Z5"
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="reference_number">Reference Number</Label>
            <Input
              id="reference_number"
              value={referenceNumber}
              onChange={(e) => setReferenceNumber(e.target.value)}
              placeholder="e.g. PO/0123"
            />
          </div>
        </div>
      </div>

      <div className="bg-white dark:bg-[#111827] rounded-lg border shadow-sm p-6 space-y-6 overflow-hidden">
        <h2 className="text-lg font-semibold border-b pb-2">Line Items</h2>
        <div className="overflow-x-auto min-w-full">
          <table className="w-full text-left border-collapse min-w-[800px] border rounded-md">
            <thead>
              <tr className="bg-slate-900 text-white text-sm">
                <th className="px-2 py-2 font-medium w-10 text-center rounded-tl-sm">#</th>
                <th className="px-2 py-2 font-medium">Product <span className="text-red-500">*</span></th>
                <th className="px-2 py-2 font-medium w-24 text-right">Qty</th>
                <th className="px-2 py-2 font-medium w-20">UOM</th>
                <th className="px-2 py-2 font-medium w-24">HSN/SAC</th>
                <th className="px-2 py-2 font-medium w-32 text-right">Rate/Cost</th>
                <th className="px-2 py-2 font-medium w-20 text-right">GST %</th>
                <th className="px-4 py-2 font-medium w-32 text-right">Amount</th>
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
                  onChange={handleItemChange}
                  onRemove={handleRemoveRow}
                  onRowEnd={handleRowEnd}
                  onMoveVertical={handleMoveVertical}
                  isNew={focusNewRowIndex === index}
                  onNewFocusComplete={() => setFocusNewRowIndex(null)}
                />
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white dark:bg-[#111827] rounded-lg border shadow-sm p-6 space-y-4">
          <h2 className="text-lg font-semibold border-b pb-2">Notes & Adjustments</h2>
          <div className="space-y-2">
            <Label htmlFor="notes">Internal Notes</Label>
            <textarea
              id="notes"
              className="flex min-h-[80px] w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Any internal notes or remarks..."
            />
          </div>
          <div className="grid grid-cols-2 gap-4 pt-4">
            <div className="space-y-2">
              <Label htmlFor="credit_amount">Credit Amount</Label>
              <Input
                id="credit_amount"
                type="number"
                step="0.01"
                min="0"
                value={creditAmount}
                onChange={(e) => setCreditAmount(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="debit_amount">Debit Amount</Label>
              <Input
                id="debit_amount"
                type="number"
                step="0.01"
                min="0"
                value={debitAmount}
                onChange={(e) => setDebitAmount(e.target.value)}
              />
            </div>
          </div>
        </div>

        <div className="bg-white dark:bg-[#111827] rounded-lg border shadow-sm p-6">
          <h2 className="text-lg font-semibold border-b pb-4 mb-4">Bill Totals</h2>
          
          <div className="space-y-3 relative">
            {isPreviewLoading && (
              <div className="absolute inset-0 bg-white dark:bg-[#111827]/50 flex items-center justify-center z-10">
                <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-brand-600"></div>
              </div>
            )}
            
            <div className="flex justify-between text-sm">
              <span className="text-gray-600 dark:text-gray-300">Taxable Amount:</span>
              <span className="font-medium text-gray-900 dark:text-white">{formatCurrency(previewData?.taxable_amount)}</span>
            </div>
            
            <div className="flex justify-between text-sm">
              <span className="text-gray-600 dark:text-gray-300">Total Tax:</span>
              <span className="font-medium text-gray-900 dark:text-white">{formatCurrency(previewData?.tax_amount)}</span>
            </div>

            {(parseFloat(creditAmount) > 0 || parseFloat(debitAmount) > 0) && (
              <>
                <div className="flex justify-between text-sm text-green-600">
                  <span>Less Credit:</span>
                  <span>-{formatCurrency(parseFloat(creditAmount))}</span>
                </div>
                <div className="flex justify-between text-sm text-red-600">
                  <span>Plus Debit:</span>
                  <span>+{formatCurrency(parseFloat(debitAmount))}</span>
                </div>
              </>
            )}
            
            <div className="border-t pt-3 mt-3 flex justify-between items-center">
              <span className="text-base font-bold text-gray-900 dark:text-white">Grand Total:</span>
              <span className="text-xl font-bold text-brand-600">{formatCurrency(previewData?.total_amount)}</span>
            </div>

            {isEdit && (
              <div className="flex justify-between items-center pt-2">
                <span className="text-sm font-medium text-gray-600 dark:text-gray-300">Balance Due:</span>
                <span className={`text-sm font-bold ${previewData?.balance_due && previewData.balance_due > 0 ? 'text-orange-600' : 'text-green-600'}`}>
                  {formatCurrency(previewData?.balance_due)}
                </span>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
