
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
    <div className="mb-6 p-4 border border-gray-200 rounded-sm bg-gray-50 flex justify-between items-center">
      <div>
        <div className="text-sm font-semibold text-gray-800 mb-1">Payment Status:</div>
        <div className="text-sm">
          <span className={`inline-block px-2 py-1 rounded text-xs font-bold uppercase ${
            hasOutstandingBalance ? 'bg-amber-100 text-amber-800' : 'bg-green-100 text-green-800'
          }`}>
            {amountPaid === 0 
              ? 'Unpaid' 
              : hasOutstandingBalance 
                ? 'Partially Paid' 
                : 'Paid'}
          </span>
        </div>
      </div>
      
      <div className="flex gap-8 text-right">
        {amountPaid > 0 && data.paymentMethod && (
          <div className="flex flex-col">
            <span className="text-xs font-bold text-gray-500 uppercase">Method</span>
            <span className="text-base font-medium text-gray-900 mt-1 capitalize">
              {data.paymentMethod.replace('_', ' ')}
            </span>
          </div>
        )}
        
        {amountPaid > 0 && data.paymentReferenceNumber && (
          <div className="flex flex-col">
            <span className="text-xs font-bold text-gray-500 uppercase">Ref #</span>
            <span className="text-base font-medium text-gray-900 mt-1">
              {data.paymentReferenceNumber}
            </span>
          </div>
        )}

        <div className="flex flex-col">
          <span className="text-xs font-bold text-gray-500 uppercase">Amount Paid</span>
          <span className="text-base font-medium text-gray-900 mt-1">
            {formatCurrency(amountPaid)}
          </span>
        </div>
        
        <div className="flex flex-col">
          <span className="text-xs font-bold text-gray-500 uppercase">Balance Due</span>
          <span className={`text-base font-bold mt-1 ${hasOutstandingBalance ? 'text-red-600' : 'text-green-600'}`}>
            {formatCurrency(balanceDue)}
          </span>
        </div>
      </div>
    </div>
  );
}
