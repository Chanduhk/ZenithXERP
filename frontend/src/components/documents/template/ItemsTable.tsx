
import type { DocumentItem } from './types';
import { formatNumber } from './utils';

interface ItemsTableProps {
  items: DocumentItem[];
  isInterState?: boolean;
}

export function ItemsTable({ items, isInterState = false }: ItemsTableProps) {
  return (
    <div className="w-full mb-0 border-x border-b border-gray-400">
      <table className="w-full text-xs text-left border-collapse">
        <thead className="bg-white border-b border-gray-400 print:table-header-group">
          <tr className="border-b border-gray-400 font-semibold text-gray-900">
            <th rowSpan={2} className="py-2 px-1 text-center border-r border-gray-400 w-7 align-middle">
              #
            </th>
            <th rowSpan={2} className="py-2 px-2 text-left border-r border-gray-400 align-middle">
              Item & Description
            </th>
            <th rowSpan={2} className="py-2 px-1 text-center border-r border-gray-400 w-20 align-middle leading-tight">
              HSN<br />/SAC
            </th>
            <th rowSpan={2} className="py-2 px-1 text-center border-r border-gray-400 w-14 align-middle">
              Qty
            </th>
            <th rowSpan={2} className="py-2 px-1.5 text-right border-r border-gray-400 w-16 align-middle">
              Rate
            </th>
            
            {isInterState ? (
              <th colSpan={2} className="py-1 px-1 text-center border-r border-gray-400">
                IGST
              </th>
            ) : (
              <>
                <th colSpan={2} className="py-1 px-1 text-center border-r border-gray-400">
                  CGST
                </th>
                <th colSpan={2} className="py-1 px-1 text-center border-r border-gray-400">
                  SGST
                </th>
              </>
            )}
            
            <th rowSpan={2} className="py-2 px-2 text-right w-20 align-middle">
              Amount
            </th>
          </tr>

          <tr className="border-t border-gray-400 font-semibold text-gray-800 text-[10px]">
            {isInterState ? (
              <>
                <th className="py-1 px-1 text-center border-r border-gray-400 w-9">%</th>
                <th className="py-1 px-1 text-right border-r border-gray-400 w-14">Amt</th>
              </>
            ) : (
              <>
                <th className="py-1 px-1 text-center border-r border-gray-400 w-8">%</th>
                <th className="py-1 px-1 text-right border-r border-gray-400 w-14">Amt</th>
                <th className="py-1 px-1 text-center border-r border-gray-400 w-8">%</th>
                <th className="py-1 px-1 text-right border-r border-gray-400 w-14">Amt</th>
              </>
            )}
          </tr>
        </thead>

        <tbody>
          {items.map((item, index) => {
            const hsn = item.hsn_sac || item.hsn_code || '-';
            const cgstRate = item.cgst_rate !== undefined ? item.cgst_rate : (item.tax_rate ? item.tax_rate / 2 : 0);
            const sgstRate = item.sgst_rate !== undefined ? item.sgst_rate : (item.tax_rate ? item.tax_rate / 2 : 0);
            const igstRate = item.igst_rate !== undefined ? item.igst_rate : (item.tax_rate || 0);

            return (
              <tr 
                key={index} 
                className="border-b border-gray-300 print:break-inside-avoid text-gray-800"
              >
                {/* Index */}
                <td className="py-1.5 px-1 text-center border-r border-gray-400 align-top">
                  {index + 1}
                </td>

                {/* Description */}
                <td className="py-1.5 px-2 border-r border-gray-400 align-top">
                  <div className="font-semibold text-gray-900 whitespace-pre-wrap break-words leading-tight">
                    {item.description}
                  </div>
                  {item.discount_amount !== undefined && item.discount_amount > 0 && (
                    <div className="text-[10px] text-red-600 mt-0.5">
                      Discount: (-) {formatNumber(item.discount_amount)}
                    </div>
                  )}
                </td>

                {/* HSN/SAC */}
                <td className="py-1.5 px-1 text-center border-r border-gray-400 align-top text-[11px] break-all leading-tight">
                  {hsn}
                </td>

                {/* Qty & Unit */}
                <td className="py-1.5 px-1 text-center border-r border-gray-400 align-top whitespace-nowrap leading-tight">
                  <div>{item.quantity}</div>
                  {item.unit && <div className="text-[10px] text-gray-500">{item.unit}</div>}
                </td>

                {/* Rate */}
                <td className="py-1.5 px-1.5 text-right border-r border-gray-400 align-top whitespace-nowrap">
                  {formatNumber(item.rate)}
                </td>

                {/* Taxes */}
                {isInterState ? (
                  <>
                    <td className="py-1.5 px-1 text-center border-r border-gray-400 align-top whitespace-nowrap">
                      {igstRate > 0 ? `${igstRate}%` : '-'}
                    </td>
                    <td className="py-1.5 px-1 text-right border-r border-gray-400 align-top whitespace-nowrap">
                      {item.igst_amount ? formatNumber(item.igst_amount) : (igstRate > 0 ? formatNumber((item.total * igstRate) / 100) : '0.00')}
                    </td>
                  </>
                ) : (
                  <>
                    <td className="py-1.5 px-1 text-center border-r border-gray-400 align-top whitespace-nowrap">
                      {cgstRate > 0 ? `${cgstRate}%` : '-'}
                    </td>
                    <td className="py-1.5 px-1 text-right border-r border-gray-400 align-top whitespace-nowrap">
                      {item.cgst_amount ? formatNumber(item.cgst_amount) : (cgstRate > 0 ? formatNumber((item.total * cgstRate) / 100) : '0.00')}
                    </td>
                    <td className="py-1.5 px-1 text-center border-r border-gray-400 align-top whitespace-nowrap">
                      {sgstRate > 0 ? `${sgstRate}%` : '-'}
                    </td>
                    <td className="py-1.5 px-1 text-right border-r border-gray-400 align-top whitespace-nowrap">
                      {item.sgst_amount ? formatNumber(item.sgst_amount) : (sgstRate > 0 ? formatNumber((item.total * sgstRate) / 100) : '0.00')}
                    </td>
                  </>
                )}

                {/* Amount */}
                <td className="py-1.5 px-2 text-right font-semibold text-gray-900 align-top whitespace-nowrap">
                  {formatNumber(item.total)}
                </td>
              </tr>
            );
          })}
          
          {items.length === 0 && (
            <tr>
              <td colSpan={isInterState ? 7 : 9} className="py-6 text-center text-gray-400">
                No items available
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

