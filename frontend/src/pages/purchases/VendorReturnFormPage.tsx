import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { ArrowLeft } from 'lucide-react';
import { vendorApi } from '@/api/vendors';
import type { Vendor } from '@/types/masterData';
import { vendorBillsApi } from '@/api/vendorBills';
import type { VendorBillResponse as VendorBill } from '@/types/vendorBill';
import { createVendorReturn, previewVendorReturn, type VendorReturn } from '@/api/vendorReturns';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

export default function VendorReturnFormPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [loading, setLoading] = useState(false);
  const [vendors, setVendors] = useState<Vendor[]>([]);
  const [selectedVendorId, setSelectedVendorId] = useState<string>('');
  
  const [bills, setBills] = useState<VendorBill[]>([]);
  const [selectedBillId, setSelectedBillId] = useState<string>('');
  
  const [returnNumber, setReturnNumber] = useState('');
  const [returnDate, setReturnDate] = useState(new Date().toISOString().split('T')[0]);
  const [notes, setNotes] = useState('');
  
  const [items, setItems] = useState<any[]>([]);
  const [previewData, setPreviewData] = useState<VendorReturn | null>(null);

  useEffect(() => {
    loadVendors();
  }, []);

  const loadVendors = async () => {
    try {
      const data = await vendorApi.getAll({});
      setVendors(data.items);
    } catch (error) {
      console.error(error);
      alert('Failed to load vendors');
    }
  };

  const loadVendorBills = async (vendorId: string) => {
    try {
      // Pass vendor_id as an exact filter — returns ALL bills for that vendor
      // regardless of payment status (paid/partially-paid/unpaid are all eligible)
      const data = await vendorBillsApi.getVendorBills({ vendor_id: vendorId, per_page: 100 });
      setBills(data.items);
    } catch (error) {
      console.error(error);
      alert('Failed to load vendor bills');
    }
  };

  const handleVendorChange = (vendorId: string) => {
    setSelectedVendorId(vendorId);
    setSelectedBillId('');
    setItems([]);
    setPreviewData(null);
    if (vendorId) {
      loadVendorBills(vendorId);
    } else {
      setBills([]);
    }
  };

  const handleBillChange = (billId: string) => {
    setSelectedBillId(billId);
    setPreviewData(null);
    const bill = bills.find(b => b.id === billId);
    if (bill) {
      const returnItems = bill.items
        .filter(i => i.product_id)
        .map(i => ({
          product_id: i.product_id,
          product: { name: i.product_name || '' },
          quantity: 0,
          max_quantity: i.quantity,
          unit: i.uom || 'Nos',
          rate: i.purchase_cost || 0,
          tax_rate: i.tax_rate,
        }));
      setItems(returnItems);
    } else {
      setItems([]);
    }
  };

  const handleItemChange = (index: number, field: string, value: any) => {
    const newItems = [...items];
    (newItems[index] as any)[field] = value;
    setItems(newItems);
  };

  const handlePreview = async () => {
    if (!selectedVendorId || !selectedBillId) {
      alert('Please select vendor and bill');
      return;
    }

    const itemsToReturn = items.filter(i => i.quantity && i.quantity > 0);
    if (itemsToReturn.length === 0) {
      alert('Please enter return quantity for at least one item');
      return;
    }

    setLoading(true);
    try {
      const payload = {
        vendor_id: selectedVendorId,
        vendor_bill_id: selectedBillId,
        return_number: returnNumber,
        return_date: returnDate,
        notes: notes,
        items: itemsToReturn
      };
      const data = await previewVendorReturn(payload);
      setPreviewData(data);
    } catch (error: any) {
      console.error(error);
      alert(error.response?.data?.detail || 'Failed to preview return');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async () => {
    if (!previewData) return;
    setLoading(true);
    try {
      const payload = {
        vendor_id: selectedVendorId,
        vendor_bill_id: selectedBillId,
        return_number: returnNumber,
        return_date: returnDate,
        notes: notes,
        items: items.filter(i => i.quantity && i.quantity > 0)
      };
      await createVendorReturn(payload);
      // Invalidate list cache so the newly-created return is visible immediately
      await queryClient.invalidateQueries({ queryKey: ['vendor-returns'] });
      navigate('/app/purchases/vendor-returns');
    } catch (error: any) {
      console.error(error);
      alert(error.response?.data?.detail || 'Failed to create vendor return');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6 pb-12">
      <div className="flex items-center gap-4">
        <Button variant="outline" onClick={() => navigate('/app/purchases/vendor-returns')} className="p-2">
          <ArrowLeft className="w-5 h-5 text-gray-500 dark:text-gray-400 dark:text-gray-500" />
        </Button>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">New Vendor Return</h1>
      </div>

      <div className="bg-white dark:bg-[#111827] rounded-xl shadow-sm border border-gray-200 dark:border-slate-800 p-6 space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="space-y-2">
            <Label htmlFor="vendor">Vendor <span className="text-red-500">*</span></Label>
            <select
              id="vendor"
              value={selectedVendorId}
              onChange={(e) => handleVendorChange(e.target.value)}
              className="w-full border border-gray-300 dark:border-slate-700 rounded-md shadow-sm focus:ring-brand-500 focus:border-brand-500 sm:text-sm px-3 py-2"
            >
              <option value="">Select Vendor</option>
              {vendors.map(v => <option key={v.id} value={v.id}>{v.name}</option>)}
            </select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="bill">Bill <span className="text-red-500">*</span></Label>
            <select
              id="bill"
              value={selectedBillId}
              onChange={(e) => handleBillChange(e.target.value)}
              disabled={!selectedVendorId}
              className="w-full border border-gray-300 dark:border-slate-700 rounded-md shadow-sm focus:ring-brand-500 focus:border-brand-500 sm:text-sm px-3 py-2 disabled:bg-gray-100"
            >
              <option value="">Select Bill</option>
              {bills.map(b => <option key={b.id} value={b.id}>{b.bill_number}</option>)}
            </select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="return_number">Return Number</Label>
            <Input
              id="return_number"
              value={returnNumber}
              onChange={(e) => setReturnNumber(e.target.value)}
              placeholder="Auto-generated if blank"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="return_date">Return Date <span className="text-red-500">*</span></Label>
            <Input
              id="return_date"
              type="date"
              value={returnDate}
              onChange={(e) => setReturnDate(e.target.value)}
              required
            />
          </div>
        </div>
      </div>

      {selectedBillId && (
        <div className="bg-white dark:bg-[#111827] rounded-xl shadow-sm border border-gray-200 dark:border-slate-800 overflow-hidden">
          <div className="p-6 border-b border-gray-200 dark:border-slate-800">
            <h2 className="text-lg font-bold text-gray-900 dark:text-white">Return Items</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm whitespace-nowrap">
              <thead className="bg-gray-50 dark:bg-slate-800/50 border-b border-gray-200 dark:border-slate-800">
                <tr>
                  <th className="px-6 py-3 font-semibold text-gray-900 dark:text-white">Product</th>
                  <th className="px-6 py-3 font-semibold text-gray-900 dark:text-white text-right">Bill Qty</th>
                  <th className="px-6 py-3 font-semibold text-gray-900 dark:text-white text-right">Return Qty</th>
                  <th className="px-6 py-3 font-semibold text-gray-900 dark:text-white text-right">Rate</th>
                  <th className="px-6 py-3 font-semibold text-gray-900 dark:text-white text-right">Tax %</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200 dark:divide-slate-800">
                {items.map((item, index) => (
                  <tr key={index}>
                    <td className="px-6 py-4">{item.product?.name || item.product_id}</td>
                    <td className="px-6 py-4 text-right">{item.max_quantity} {item.unit}</td>
                    <td className="px-6 py-4 text-right">
                      <Input
                        type="number"
                        min="0"
                        max={item.max_quantity}
                        step="any"
                        value={item.quantity}
                        onChange={(e) => handleItemChange(index, 'quantity', parseFloat(e.target.value) || 0)}
                        className="w-24 ml-auto text-right"
                      />
                    </td>
                    <td className="px-6 py-4 text-right">{item.rate}</td>
                    <td className="px-6 py-4 text-right">{item.tax_rate}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          
          <div className="p-6 border-t border-gray-200 dark:border-slate-800">
            <Label htmlFor="notes">Notes</Label>
            <textarea
              id="notes"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              className="mt-1 block w-full rounded-md border-gray-300 dark:border-slate-700 shadow-sm focus:border-brand-500 focus:ring-brand-500 sm:text-sm border p-2"
              rows={3}
            />
            
            <div className="mt-4 flex justify-end">
              <Button onClick={handlePreview} disabled={loading} variant="secondary">
                {loading ? 'Calculating...' : 'Calculate Preview'}
              </Button>
            </div>
          </div>
        </div>
      )}

      {previewData && (
        <div className="bg-white dark:bg-[#111827] rounded-xl shadow-sm border border-gray-200 dark:border-slate-800 overflow-hidden">
          <div className="p-6 border-b border-gray-200 dark:border-slate-800 flex justify-between items-center">
            <h2 className="text-lg font-bold text-gray-900 dark:text-white">Preview Summary</h2>
            <div className="text-xl font-bold">Total: {previewData.total_amount?.toFixed(2)}</div>
          </div>
          
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm whitespace-nowrap">
              <thead className="bg-gray-50 dark:bg-slate-800/50 border-b border-gray-200 dark:border-slate-800">
                <tr>
                  <th className="px-6 py-3 font-semibold text-gray-900 dark:text-white">Product</th>
                  <th className="px-6 py-3 font-semibold text-gray-900 dark:text-white text-right">Qty</th>
                  <th className="px-6 py-3 font-semibold text-gray-900 dark:text-white text-right">Rate</th>
                  <th className="px-6 py-3 font-semibold text-gray-900 dark:text-white text-right">Tax</th>
                  <th className="px-6 py-3 font-semibold text-gray-900 dark:text-white text-right">Total</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200 dark:divide-slate-800">
                {previewData.items.map((item: any, idx: number) => (
                  <tr key={idx}>
                    <td className="px-6 py-4">{items.find(i => i.product_id === item.product_id)?.product?.name || item.product_id}</td>
                    <td className="px-6 py-4 text-right">{item.quantity}</td>
                    <td className="px-6 py-4 text-right">{item.rate}</td>
                    <td className="px-6 py-4 text-right">{item.tax_amount?.toFixed(2)}</td>
                    <td className="px-6 py-4 text-right">{item.total_amount?.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="p-6 border-t border-gray-200 dark:border-slate-800 flex justify-end">
            <Button onClick={handleSubmit} disabled={loading}>
              {loading ? 'Saving...' : 'Submit Return'}
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
