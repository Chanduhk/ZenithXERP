
import type { DocumentItem } from './types';
import { formatCurrency } from './utils';

interface ItemsTableProps {
  items: DocumentItem[];
}

export function ItemsTable({ items }: ItemsTableProps) {
  // Check if we need to show tax and discount columns
  const hasDiscount = items.some(item => (item.discount_amount || 0) > 0);
  const hasTax = items.some(item => (item.tax_rate || 0) > 0);

  return (
    <div className="w-full mb-6">
      <table className="w-full text-sm text-left border-collapse">
        <thead className="bg-gray-800 text-white border border-gray-800 print:table-header-group">
          <tr>
            <th className="py-2 px-3 font-semibold text-center w-12">#</th>
            <th className="py-2 px-3 font-semibold">Description</th>
            <th className="py-2 px-3 font-semibold text-right">Qty</th>
            <th className="py-2 px-3 font-semibold text-right">Rate</th>
            {hasDiscount && <th className="py-2 px-3 font-semibold text-right">Discount</th>}
            {hasTax && <th className="py-2 px-3 font-semibold text-right">Tax</th>}
            <th className="py-2 px-3 font-semibold text-right">Amount</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item, index) => {
            // Calculate tax display string
            const taxStr = item.tax_rate ? `${item.tax_rate}%` : '-';
            
            return (
              <tr 
                key={index} 
                className="border-b border-gray-200 border-x print:break-inside-avoid"
              >
                <td className="py-3 px-3 text-center text-gray-600 align-top">
                  {index + 1}
                </td>
                <td className="py-3 px-3 align-top">
                  <div className="font-medium text-gray-900 whitespace-pre-wrap break-words">
                    {item.description}
                  </div>
                  {item.hsn_code && (
                    <div className="text-xs text-gray-500 mt-1">HSN/SAC: {item.hsn_code}</div>
                  )}
                </td>
                <td className="py-3 px-3 text-right align-top whitespace-nowrap">
                  {item.quantity} <span className="text-xs text-gray-500">{item.unit || ''}</span>
                </td>
                <td className="py-3 px-3 text-right align-top whitespace-nowrap">
                  {formatCurrency(item.rate)}
                </td>
                
                {hasDiscount && (
                  <td className="py-3 px-3 text-right align-top whitespace-nowrap text-red-600">
                    {item.discount_amount ? formatCurrency(item.discount_amount) : '-'}
                  </td>
                )}
                
                {hasTax && (
                  <td className="py-3 px-3 text-right align-top whitespace-nowrap text-gray-600">
                    {taxStr}
                  </td>
                )}
                
                <td className="py-3 px-3 text-right font-medium align-top whitespace-nowrap">
                  {formatCurrency(item.total)}
                </td>
              </tr>
            );
          })}
          
          {items.length === 0 && (
            <tr>
              <td colSpan={10} className="py-8 text-center text-gray-400 border border-t-0 border-gray-200">
                No items available
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
