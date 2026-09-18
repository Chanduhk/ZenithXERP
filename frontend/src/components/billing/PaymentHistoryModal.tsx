
import { FormModal } from '../master-data/FormModal';
import type { PaymentResponse } from '@/types/invoice';
import { format } from 'date-fns';

interface PaymentHistoryModalProps {
  isOpen: boolean;
  onClose: () => void;
  invoiceNumber: string;
  payments: PaymentResponse[];
}

export function PaymentHistoryModal({ isOpen, onClose, invoiceNumber, payments }: PaymentHistoryModalProps) {
  return (
    <FormModal isOpen={isOpen} onClose={onClose} title={`Payment History - ${invoiceNumber}`}>
      <div className="space-y-4">
        {payments.length === 0 ? (
          <div className="text-center py-8 text-gray-500 dark:text-gray-400 dark:text-gray-500 bg-gray-50 dark:bg-slate-800/50 rounded-lg border border-gray-100 dark:border-slate-800">
            No payments recorded yet.
          </div>
        ) : (
          <div className="overflow-hidden rounded-lg border border-gray-200 dark:border-slate-800 shadow-sm">
            <table className="min-w-full divide-y divide-gray-200 dark:divide-slate-800">
              <thead className="bg-gray-50 dark:bg-slate-800/50">
                <tr>
                  <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 dark:text-gray-500 uppercase tracking-wider">
                    Date
                  </th>
                  <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 dark:text-gray-500 uppercase tracking-wider">
                    Method
                  </th>
                  <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 dark:text-gray-500 uppercase tracking-wider">
                    Reference
                  </th>
                  <th scope="col" className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-400 dark:text-gray-500 uppercase tracking-wider">
                    Amount
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white dark:bg-[#111827] dark:bg-[#111827] divide-y divide-gray-200 dark:divide-slate-800">
                {payments.map((payment) => (
                  <tr key={payment.id} className="hover:bg-gray-50 dark:bg-slate-800/50 dark:hover:bg-slate-800/50">
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 dark:text-gray-200">
                      {format(new Date(payment.payment_date), 'dd-MMM-yyyy')}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500">
                      {payment.payment_method.replace('_', ' ').toUpperCase()}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500">
                      {payment.reference_number || '-'}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 dark:text-gray-200 text-right font-medium">
                      Rs {payment.amount.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot className="bg-gray-50 dark:bg-slate-800/50 font-semibold text-gray-900 dark:text-white">
                <tr>
                  <td colSpan={3} className="px-6 py-3 text-right text-sm">
                    Total Paid
                  </td>
                  <td className="px-6 py-3 text-right text-sm">
                    Rs {payments.reduce((sum, p) => sum + p.amount, 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>
        )}
        
        <div className="flex justify-end pt-4">
          <button
            type="button"
            className="inline-flex items-center justify-center rounded-md text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:opacity-50 disabled:pointer-events-none ring-offset-background bg-slate-900 text-white hover:bg-slate-900/90 dark:bg-slate-700 dark:hover:bg-slate-600 h-10 py-2 px-4"
            onClick={onClose}
          >
            Close
          </button>
        </div>
      </div>
    </FormModal>
  );
}
