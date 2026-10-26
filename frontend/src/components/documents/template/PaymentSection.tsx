
import type { DocumentData } from './types';
import { formatCurrency } from './utils';

interface PaymentSectionProps {
  data: DocumentData;
}

export function PaymentSection({ data }: PaymentSectionProps) {
  // Only render for invoices
  if (data.type !== 'invoice') return null;

  // If there's no payment data at all, skip
  if (data.amountPaid === undefined && data.balanceDue === undefined) {
    return null;
  }

  const amountPaid = data.amountPaid || 0;
  const balanceDue = data.balanceDue || 0;
  const hasOutstandingBalance = balanceDue > 0;

  return (
    <div className="mb-3 p-2 border border-gray-300 rounded text-xs text-gray-800 bg-gray-50/50">
      <div className="flex items-center justify-between mb-1.5 pb-1 border-b border-gray-200">
        <div className="font-bold text-gray-900">Payment Details</div>
        <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
          amountPaid === 0 
            ? 'bg-gray-200 text-gray-700' 
            : hasOutstandingBalance 
              ? 'bg-amber-100 text-amber-800' 
              : 'bg-green-100 text-green-800'
        }`}>
          {amountPaid === 0 
            ? 'Unpaid' 
            : hasOutstandingBalance 
              ? 'Partially Paid' 
              : 'Paid'}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-x-2 gap-y-1 text-[11px]">
        {amountPaid > 0 && data.paymentMethod && (
          <div>
            <span className="text-gray-500 font-medium mr-1">Method:</span>
            <span className="font-semibold capitalize">{data.paymentMethod.replace('_', ' ')}</span>
          </div>
        )}
        {amountPaid > 0 && data.paymentReferenceNumber && (
          <div>
            <span className="text-gray-500 font-medium mr-1">Ref #:</span>
            <span className="font-semibold">{data.paymentReferenceNumber}</span>
          </div>
        )}
        <div>
          <span className="text-gray-500 font-medium mr-1">Paid:</span>
          <span className="font-semibold text-gray-900">{formatCurrency(amountPaid)}</span>
        </div>
        <div>
          <span className="text-gray-500 font-medium mr-1">Balance:</span>
          <span className={`font-bold ${hasOutstandingBalance ? 'text-red-600' : 'text-green-700'}`}>
            {formatCurrency(balanceDue)}
          </span>
        </div>
      </div>
    </div>
  );
}

