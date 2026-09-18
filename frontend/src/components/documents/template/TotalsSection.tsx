
import type { DocumentData } from './types';
import { formatCurrency } from './utils';

interface TotalsSectionProps {
  data: DocumentData;
}

export function TotalsSection({ data }: TotalsSectionProps) {
  return (
    <div className="flex justify-end mb-6">
      <div className="w-1/2 min-w-[300px]">
        <div className="flex flex-col gap-2 text-sm text-gray-700">
          
          {/* Subtotal */}
          <div className="flex justify-between py-1">
            <span className="font-medium">Subtotal</span>
            <span>{formatCurrency(data.subtotal)}</span>
          </div>

          {/* Discount */}
          {data.discount > 0 && (
            <div className="flex justify-between py-1 text-red-600">
              <span className="font-medium">Discount</span>
              <span>-{formatCurrency(data.discount)}</span>
            </div>
          )}

          {/* Taxable Amount */}
          {data.taxableAmount !== undefined && (
            <div className="flex justify-between py-1 border-t border-gray-100 mt-1 pt-2">
              <span className="font-medium">Taxable Amount</span>
              <span>{formatCurrency(data.taxableAmount)}</span>
            </div>
          )}

          {/* Taxes - Dynamically rendered if present */}
          {(data.cgstTotal || 0) > 0 && (
            <div className="flex justify-between py-1">
              <span className="font-medium">CGST</span>
              <span>{formatCurrency(data.cgstTotal)}</span>
            </div>
          )}
          
          {(data.sgstTotal || 0) > 0 && (
            <div className="flex justify-between py-1">
              <span className="font-medium">SGST</span>
              <span>{formatCurrency(data.sgstTotal)}</span>
            </div>
          )}
          
          {(data.igstTotal || 0) > 0 && (
            <div className="flex justify-between py-1">
              <span className="font-medium">IGST</span>
              <span>{formatCurrency(data.igstTotal)}</span>
            </div>
          )}

          {/* Round Off */}
          {(data.roundOff !== undefined && data.roundOff !== 0) && (
            <div className="flex justify-between py-1">
              <span className="font-medium">Round Off</span>
              <span>{formatCurrency(data.roundOff)}</span>
            </div>
          )}

          {/* Grand Total */}
          <div className="flex justify-between py-3 border-t-2 border-gray-800 mt-2">
            <span className="text-lg font-bold text-gray-900">Grand Total</span>
            <span className="text-lg font-bold text-gray-900">
              {formatCurrency(data.grandTotal)}
            </span>
          </div>

        </div>
      </div>
    </div>
  );
}
