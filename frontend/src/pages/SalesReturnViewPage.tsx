import { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Ban } from 'lucide-react';
import { getSalesReturn, cancelSalesReturn, type SalesReturn } from '@/api/salesReturns';
import { formatCurrency } from '@/lib/utils';
import { formatDate } from '@/utils/dateUtils';
import { Button } from '@/components/ui/button';
import { ConfirmationDialog } from '@/components/master-data/ConfirmationDialog';

export default function SalesReturnViewPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [salesReturn, setSalesReturn] = useState<SalesReturn | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [isCancelDialogOpen, setIsCancelDialogOpen] = useState(false);
  const [isCancelling, setIsCancelling] = useState(false);

  useEffect(() => {
    if (id) {
      loadReturn(id);
    }
  }, [id]);

  const loadReturn = async (returnId: string) => {
    setLoading(true);
    try {
      const data = await getSalesReturn(returnId);
      setSalesReturn(data);
      setError('');
    } catch (err: any) {
      console.error(err);
      setError(err.response?.data?.detail || 'Failed to load sales return');
    } finally {
      setLoading(false);
    }
  };


  const handleCancel = async () => {
    if (!id) return;
    setIsCancelling(true);
    try {
      await cancelSalesReturn(id);
      setIsCancelDialogOpen(false);
      loadReturn(id);
    } catch (err: any) {
      console.error(err);
      alert(err.response?.data?.detail || 'Failed to cancel return');
    } finally {
      setIsCancelling(false);
    }
  };

  if (loading && !salesReturn) {
    return <div className="p-8 text-center text-gray-500 dark:text-gray-400 dark:text-gray-500">Loading...</div>;
  }

  if (error || !salesReturn) {
    return <div className="p-8 text-center text-red-500">{error || 'Sales return not found'}</div>;
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6 pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div className="flex items-center gap-4">
          <Button variant="outline" onClick={() => navigate('/app/sales-returns')} className="p-2">
            <ArrowLeft className="w-5 h-5 text-gray-500 dark:text-gray-400 dark:text-gray-500" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white flex items-center gap-3">
              Return {salesReturn.return_number}
              <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium uppercase
                ${salesReturn.status === 'posted' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`}
              >
                {salesReturn.status}
              </span>
            </h1>
          </div>
        </div>
        
        <div className="flex gap-2 flex-wrap justify-end">
          {salesReturn.status === 'posted' && (
            <Button 
              variant="outline" 
              className="text-red-600 hover:text-red-700 hover:bg-red-50"
              onClick={() => setIsCancelDialogOpen(true)}
            >
              <Ban className="w-4 h-4 mr-2" />
              Cancel Return
            </Button>
          )}
        </div>
      </div>

      <div id="sales-return-view-area" className="space-y-6">

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white dark:bg-[#111827] rounded-xl shadow-sm border border-gray-200 dark:border-slate-800 p-6">
          <h2 className="text-sm font-semibold text-gray-900 dark:text-white uppercase tracking-wider mb-4">Customer Details</h2>
          <div className="space-y-1">
            <p className="text-lg font-medium text-gray-900 dark:text-white">{salesReturn.customer?.name || 'Unknown'}</p>
          </div>
        </div>

        <div className="bg-white dark:bg-[#111827] rounded-xl shadow-sm border border-gray-200 dark:border-slate-800 p-6">
          <h2 className="text-sm font-semibold text-gray-900 dark:text-white uppercase tracking-wider mb-4">Return Information</h2>
          <dl className="grid grid-cols-2 gap-y-4">
            <div>
              <dt className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500">Return Date</dt>
              <dd className="text-sm font-medium text-gray-900 dark:text-white">{formatDate(salesReturn.return_date)}</dd>
            </div>
            <div>
              <dt className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500">Source Invoice</dt>
              <dd className="text-sm font-medium text-brand-600">{salesReturn.invoice?.invoice_number || 'N/A'}</dd>
            </div>
          </dl>
          {salesReturn.notes && (
            <div className="mt-4">
              <dt className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500">Notes</dt>
              <dd className="text-sm text-gray-900 dark:text-white mt-1">{salesReturn.notes}</dd>
            </div>
          )}
        </div>
      </div>

      {/* Items Table */}
      <div className="bg-white dark:bg-[#111827] rounded-xl shadow-sm border border-gray-200 dark:border-slate-800 overflow-hidden">
        <div className="p-6 border-b border-gray-200 dark:border-slate-800">
          <h2 className="text-lg font-bold text-gray-900 dark:text-white">Returned Items</h2>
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
              {salesReturn.items.map((item: any, idx: number) => (
                <tr key={idx} className="hover:bg-gray-50 dark:bg-slate-800/50">
                  <td className="px-6 py-4 text-gray-900 dark:text-white">{item.product?.name || item.product_id}</td>
                  <td className="px-6 py-4 text-right text-gray-900 dark:text-white">{item.quantity} {item.unit || item.uom || ''}</td>
                  <td className="px-6 py-4 text-right text-gray-900 dark:text-white">{formatCurrency(item.rate || item.unit_price || 0)}</td>
                  <td className="px-6 py-4 text-right text-gray-900 dark:text-white">{formatCurrency(item.tax_amount || 0)}</td>
                  <td className="px-6 py-4 text-right font-medium text-gray-900 dark:text-white">{formatCurrency(item.total_amount || item.total || 0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="p-6 bg-gray-50 dark:bg-slate-800/50 border-t border-gray-200 dark:border-slate-800">
          <div className="flex justify-end">
            <div className="w-64 space-y-3">
              <div className="flex justify-between text-base font-bold text-gray-900 dark:text-white pt-3 border-t border-gray-300 dark:border-slate-700">
                <span>Grand Total:</span>
                <span>{formatCurrency(salesReturn.total_amount)}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
      </div>

      <ConfirmationDialog
        isOpen={isCancelDialogOpen}
        onCancel={() => setIsCancelDialogOpen(false)}
        onConfirm={handleCancel}
        title="Cancel Sales Return"
        message="Are you sure you want to cancel this return? This will reverse the stock movements and cannot be undone."
        isLoading={isCancelling}
      />
    </div>
  );
}
