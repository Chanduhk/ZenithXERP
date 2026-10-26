
import type { DocumentData } from './types';
import { formatNumber } from './utils';

interface TotalsSectionProps {
  data: DocumentData;
}

export function TotalsSection({ data }: TotalsSectionProps) {
  return (
    <div className="w-full text-xs text-gray-800">
      <table className="w-full border-collapse">
        <tbody>
          {/* Sub Total */}
          <tr>
            <td className="py-1 text-right font-medium text-gray-700 pr-3">Sub Total</td>
            <td className="py-1 text-right font-semibold text-gray-900 w-28">
              {formatNumber(data.subtotal)}
            </td>
          </tr>

          {/* Discount */}
          {data.discount > 0 && (
            <tr>
              <td className="py-1 text-right font-medium text-gray-700 pr-3">Discount</td>
              <td className="py-1 text-right font-semibold text-red-600">
                (-) {formatNumber(data.discount)}
              </td>
            </tr>
          )}

          {/* Taxable Amount (if different) */}
          {data.taxableAmount !== undefined && data.taxableAmount > 0 && data.taxableAmount !== data.subtotal && (
            <tr>
              <td className="py-1 text-right font-medium text-gray-700 pr-3">Taxable Amount</td>
              <td className="py-1 text-right font-semibold text-gray-900">
                {formatNumber(data.taxableAmount)}
              </td>
            </tr>
          )}

          {/* CGST */}
          {Boolean(data.cgstTotal && data.cgstTotal > 0) && (
            <tr>
              <td className="py-1 text-right font-medium text-gray-700 pr-3">CGST</td>
              <td className="py-1 text-right font-semibold text-gray-900">
                {formatNumber(data.cgstTotal)}
              </td>
            </tr>
          )}

          {/* SGST */}
          {Boolean(data.sgstTotal && data.sgstTotal > 0) && (
            <tr>
              <td className="py-1 text-right font-medium text-gray-700 pr-3">SGST</td>
              <td className="py-1 text-right font-semibold text-gray-900">
                {formatNumber(data.sgstTotal)}
              </td>
            </tr>
          )}

          {/* IGST */}
          {Boolean(data.igstTotal && data.igstTotal > 0) && (
            <tr>
              <td className="py-1 text-right font-medium text-gray-700 pr-3">IGST</td>
              <td className="py-1 text-right font-semibold text-gray-900">
                {formatNumber(data.igstTotal)}
              </td>
            </tr>
          )}

          {/* Rounding / Round Off */}
          {data.roundOff !== undefined && data.roundOff !== 0 && (
            <tr>
              <td className="py-1 text-right font-medium text-gray-700 pr-3">Rounding</td>
              <td className="py-1 text-right font-semibold text-gray-900">
                {data.roundOff > 0 ? `+${formatNumber(data.roundOff)}` : formatNumber(data.roundOff)}
              </td>
            </tr>
          )}

          {/* Total */}
          <tr className="border-t border-b border-gray-400 font-bold">
            <td className="py-1.5 text-right text-xs font-bold text-gray-900 pr-3">Total</td>
            <td className="py-1.5 text-right text-sm font-extrabold text-gray-900">
              ₹{formatNumber(data.grandTotal)}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}

