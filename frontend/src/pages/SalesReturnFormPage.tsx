import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { ArrowLeft } from 'lucide-react';
import { customerApi } from '@/api/customers';
import type { Customer } from '@/types/masterData';
import { getInvoices, getInvoice } from '@/api/invoices';
import type { InvoiceListResponse } from '@/types/invoice';
import { createSalesReturn, previewSalesReturn, type SalesReturn } from '@/api/salesReturns';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

export default function SalesReturnFormPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [loading, setLoading] = useState(false);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [selectedCustomerId, setSelectedCustomerId] = useState<string>('');
  
  const [invoices, setInvoices] = useState<InvoiceListResponse[]>([]);
  const [selectedInvoiceId, setSelectedInvoiceId] = useState<string>('');
  
  const [returnNumber, setReturnNumber] = useState('');
  const [returnDate, setReturnDate] = useState(new Date().toISOString().split('T')[0]);
  const [notes, setNotes] = useState('');
  
  const [items, setItems] = useState<any[]>([]);
  const [previewData, setPreviewData] = useState<SalesReturn | null>(null);

  useEffect(() => {
    loadCustomers();
  }, []);

  const loadCustomers = async () => {
    try {
      const data = await customerApi.getAll({});
      setCustomers(data.items);
    } catch (error) {
      console.error(error);
      alert('Failed to load customers');
    }
  };

  const loadCustomerInvoices = async (customerId: string) => {
    try {
      const data = await getInvoices({ customer_id: customerId });
      const validStatuses = ['pending', 'partially_paid', 'paid', 'overdue', 'sent', 'posted'];
      setInvoices(data.items.filter((i: any) => validStatuses.includes(i.status)));
    } catch (error) {
      console.error(error);
      alert('Failed to load customer invoices');
    }
  };

  const handleCustomerChange = (customerId: string) => {
    setSelectedCustomerId(customerId);
    setSelectedInvoiceId('');
    setItems([]);
    setPreviewData(null);
    if (customerId) {
      loadCustomerInvoices(customerId);
    } else {
      setInvoices([]);
    }
  };

  const handleInvoiceChange = async (invoiceId: string) => {
    setSelectedInvoiceId(invoiceId);
    setPreviewData(null);
    if (invoiceId) {
      try {
        const invoice = await getInvoice(invoiceId);
        const returnItems = invoice.items
          .filter(i => i.product_id)
          .map(i => ({
            product_id: i.product_id,
            product: { name: i.description || '' },
            quantity: 0,
            max_quantity: i.quantity,
            unit: i.unit || 'Nos',
            rate: i.rate,
            tax_rate: i.tax_rate,
          }));
        setItems(returnItems);
      } catch (error) {
        console.error(error);
        alert('Failed to load invoice details');
        setItems([]);
      }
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
    if (!selectedCustomerId || !selectedInvoiceId) {
      alert('Please select customer and invoice');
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
        customer_id: selectedCustomerId,
        invoice_id: selectedInvoiceId,
        return_number: returnNumber,
        return_date: returnDate,
        notes: notes,
        items: itemsToReturn
      };
      const data = await previewSalesReturn(payload);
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
        customer_id: selectedCustomerId,
        invoice_id: selectedInvoiceId,
        return_number: returnNumber,
        return_date: returnDate,
        notes: notes,
        items: items.filter(i => i.quantity && i.quantity > 0)
      };
      await createSalesReturn(payload);
      // Invalidate list cache so the newly-created return is visible immediately
      await queryClient.invalidateQueries({ queryKey: ['sales-returns'] });
      navigate('/app/sales-returns');
    } catch (error: any) {
      console.error(error);
      alert(error.response?.data?.detail || 'Failed to create sales return');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6 pb-12">
      <div className="flex items-center gap-4">
        <Button variant="outline" onClick={() => navigate('/app/sales-returns')} className="p-2">
          <ArrowLeft className="w-5 h-5 text-gray-500 dark:text-gray-400 dark:text-gray-500" />
        </Button>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">New Sales Return</h1>
      </div>

      <div className="bg-white dark:bg-[#111827] rounded-xl shadow-sm border border-gray-200 dark:border-slate-800 p-6 space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="space-y-2">
            <Label htmlFor="customer">Customer <span className="text-red-500">*</span></Label>
            <select
              id="customer"
              value={selectedCustomerId}
              onChange={(e) => handleCustomerChange(e.target.value)}
              className="w-full border border-gray-300 dark:border-slate-700 rounded-md shadow-sm focus:ring-brand-500 focus:border-brand-500 sm:text-sm px-3 py-2"
            >
              <option value="">Select Customer</option>
              {customers.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="invoice">Invoice <span className="text-red-500">*</span></Label>
            <select
              id="invoice"
              value={selectedInvoiceId}
              onChange={(e) => handleInvoiceChange(e.target.value)}
              disabled={!selectedCustomerId}
              className="w-full border border-gray-300 dark:border-slate-700 rounded-md shadow-sm focus:ring-brand-500 focus:border-brand-500 sm:text-sm px-3 py-2 disabled:bg-gray-100"
            >
              <option value="">Select Invoice</option>
              {invoices.map(i => <option key={i.id} value={i.id}>{i.invoice_number}</option>)}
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

      {selectedInvoiceId && (
        <div className="bg-white dark:bg-[#111827] rounded-xl shadow-sm border border-gray-200 dark:border-slate-800 overflow-hidden">
          <div className="p-6 border-b border-gray-200 dark:border-slate-800">
            <h2 className="text-lg font-bold text-gray-900 dark:text-white">Return Items</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm whitespace-nowrap">
              <thead className="bg-gray-50 dark:bg-slate-800/50 border-b border-gray-200 dark:border-slate-800">
                <tr>
                  <th className="px-6 py-3 font-semibold text-gray-900 dark:text-white">Product</th>
                  <th className="px-6 py-3 font-semibold text-gray-900 dark:text-white text-right">Invoice Qty</th>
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
