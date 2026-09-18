import { useParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, Edit } from 'lucide-react';
import { vendorBillsApi } from '@/api/vendorBills';
import { Button } from '@/components/ui/button';
import { formatDate } from '@/utils/dateUtils';

export default function VendorBillViewPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const { data: bill, isLoading, error } = useQuery({
    queryKey: ['vendorBill', id],
    queryFn: () => vendorBillsApi.getVendorBill(id as string),
    enabled: !!id,
  });

  if (isLoading) return <div className="p-8 text-center text-slate-500 dark:text-slate-400">Loading vendor bill...</div>;
  if (error || !bill) return <div className="p-8 text-center text-red-500">Failed to load vendor bill.</div>;


  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR'
    }).format(amount);
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'unpaid': return <span className="bg-slate-100 text-slate-800 dark:text-slate-200 px-3 py-1 rounded-full text-sm font-semibold">UNPAID</span>;
      case 'paid': return <span className="bg-green-100 text-green-800 px-3 py-1 rounded-full text-sm font-semibold">PAID</span>;
      case 'partially_paid': return <span className="bg-yellow-100 text-yellow-800 px-3 py-1 rounded-full text-sm font-semibold">PARTIAL</span>;
      default: return <span className="bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-sm font-semibold uppercase">{status.replace('_', ' ')}</span>;
    }
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <Button variant="outline" size="icon" onClick={() => navigate('/app/vendor-bills')}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white flex items-center gap-3">
              {bill.bill_number}
              {getStatusBadge(bill.payment_status)}
            </h1>
            <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
              {formatDate(bill.bill_date)}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2 flex-wrap justify-end">
          {bill.payment_status === 'unpaid' && (
            <Button variant="outline" onClick={() => navigate(`/app/vendor-bills/${bill.id}/edit`)}>
              <Edit className="h-4 w-4 mr-2" />
              Edit
            </Button>
          )}
        </div>
      </div>

      {/* Content */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Main Details */}
        <div className="md:col-span-2 space-y-6">
          {/* Vendor Info */}
          <div className="bg-white dark:bg-[#111827] rounded-lg shadow-sm border border-slate-200 dark:border-slate-800 p-6">
            <h2 className="text-lg font-semibold text-slate-900 dark:text-white mb-4">Bill Details</h2>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-sm text-slate-500 dark:text-slate-400">Vendor</p>
                <p className="font-medium">{bill.vendor_name || bill.vendor_id}</p>
                {bill.supplier_gstin && (
                  <p className="text-sm mt-1 text-slate-500 dark:text-slate-400">Supplier GSTIN: <span className="font-medium text-slate-900 dark:text-white">{bill.supplier_gstin}</span></p>
                )}
              </div>
              <div>
                <p className="text-sm text-slate-500 dark:text-slate-400">Due Date</p>
                <p className="font-medium">{bill.due_date ? formatDate(bill.due_date) : '-'}</p>
              </div>
              {bill.reference_number && (
                <div>
                  <p className="text-sm text-slate-500 dark:text-slate-400">Reference Number</p>
                  <p className="font-medium">{bill.reference_number}</p>
                </div>
              )}
            </div>
          </div>

          {/* Line Items */}
          <div className="bg-white dark:bg-[#111827] rounded-lg shadow-sm border border-slate-200 dark:border-slate-800 p-0 overflow-hidden">
            <div className="p-6 border-b border-slate-200 dark:border-slate-800">
              <h2 className="text-lg font-semibold text-slate-900 dark:text-white">Line Items</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-xs text-slate-500 dark:text-slate-400 uppercase bg-slate-50 dark:bg-slate-800/50">
                  <tr>
                    <th className="px-6 py-3 font-medium">Product / Description</th>
                    <th className="px-6 py-3 font-medium text-right">Qty</th>
                    <th className="px-6 py-3 font-medium">Unit</th>
                    <th className="px-6 py-3 font-medium text-right">Cost</th>
                    <th className="px-6 py-3 font-medium text-right">Tax %</th>
                    <th className="px-6 py-3 font-medium text-right">Total</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {bill.items.map((item) => (
                    <tr key={item.id} className="hover:bg-slate-50 dark:bg-slate-800/50/50">
                      <td className="px-6 py-4 font-medium text-slate-900 dark:text-white">
                        {item.product_name || item.product_id}
                        {item.description && <div className="text-xs text-slate-500 dark:text-slate-400 font-normal mt-1">{item.description}</div>}
                      </td>
                      <td className="px-6 py-4 text-right text-slate-600 dark:text-slate-400">{item.quantity}</td>
                      <td className="px-6 py-4 text-slate-500 dark:text-slate-400">{item.uom}</td>
                      <td className="px-6 py-4 text-right text-slate-600 dark:text-slate-400">{formatCurrency(item.purchase_cost)}</td>
                      <td className="px-6 py-4 text-right text-slate-500 dark:text-slate-400">{item.tax_rate}%</td>
                      <td className="px-6 py-4 text-right font-medium text-slate-900 dark:text-white">{formatCurrency(item.total_amount)}</td>
                    </tr>
                  ))}
                  {bill.items.length === 0 && (
                    <tr>
                      <td colSpan={6} className="px-6 py-4 text-center text-slate-500 dark:text-slate-400">No items</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Notes */}
          {bill.notes && (
            <div className="bg-white dark:bg-[#111827] rounded-lg shadow-sm border border-slate-200 dark:border-slate-800 p-6 space-y-4">
              <div>
                <h3 className="text-sm font-semibold text-slate-900 dark:text-white">Notes</h3>
                <p className="mt-1 text-sm text-slate-600 dark:text-slate-400 whitespace-pre-wrap">{bill.notes}</p>
              </div>
            </div>
          )}
        </div>

        {/* Sidebar (Totals) */}
        <div className="space-y-6">
          <div className="bg-white dark:bg-[#111827] rounded-lg shadow-sm border border-slate-200 dark:border-slate-800 p-6">
            <h2 className="text-lg font-semibold text-slate-900 dark:text-white mb-4">Summary</h2>
            <div className="space-y-3 text-sm">
              <div className="flex justify-between text-slate-600 dark:text-slate-400">
                <span>Taxable Amount</span>
                <span>{formatCurrency(bill.taxable_amount)}</span>
              </div>
              <div className="flex justify-between text-slate-600 dark:text-slate-400">
                <span>Total Tax</span>
                <span>{formatCurrency(bill.tax_amount)}</span>
              </div>
              
              {bill.credit_amount > 0 && (
                <div className="flex justify-between text-green-600">
                  <span>Less Credit</span>
                  <span>-{formatCurrency(bill.credit_amount)}</span>
                </div>
              )}

              {bill.debit_amount > 0 && (
                <div className="flex justify-between text-red-600">
                  <span>Plus Debit</span>
                  <span>+{formatCurrency(bill.debit_amount)}</span>
                </div>
              )}
              
              <div className="border-t pt-3 mt-3 flex justify-between items-center">
                <span className="text-base font-bold text-slate-900 dark:text-white">Grand Total</span>
                <span className="text-xl font-bold text-slate-900 dark:text-white">{formatCurrency(bill.total_amount)}</span>
              </div>

              <div className="flex justify-between items-center pt-2">
                <span className="text-sm font-medium text-slate-600 dark:text-slate-400">Amount Paid</span>
                <span className="text-sm font-medium text-green-600">{formatCurrency(bill.amount_paid)}</span>
              </div>

              <div className="flex justify-between items-center border-t pt-3 mt-3">
                <span className="text-base font-bold text-slate-900 dark:text-white">Balance Due</span>
                <span className={`text-xl font-bold ${bill.balance_due > 0 ? 'text-orange-600' : 'text-green-600'}`}>
                  {formatCurrency(bill.balance_due)}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
