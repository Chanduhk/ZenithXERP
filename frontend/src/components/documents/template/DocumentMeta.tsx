
import type { DocumentData } from './types';
import { formatDate } from './utils';

interface DocumentMetaProps {
  data: DocumentData;
}

export function DocumentMeta({ data }: DocumentMetaProps) {
  const isInvoice = data.type === 'invoice';
  const placeOfSupply = data.placeOfSupply || data.customer?.billing_state || data.customer?.state || data.company?.state || '-';

  return (
    <div className="w-full border border-gray-400 text-xs text-gray-800 mb-0">
      <div className="grid grid-cols-2 divide-x divide-gray-400">
        {/* Left: Document Bill No.: and Date Date: */}
        <div className="p-2 space-y-0.5">
          <div className="flex items-center">
            <span className="font-bold w-11">Bill No.</span>
            <span className="font-bold mr-2">:</span>
            <span className="font-bold text-gray-900">{data.documentNumber}</span>
          </div>
          <div className="flex items-center">
            <span className="font-bold w-13">Bill Date</span>
            <span className="font-bold mr-2">:</span>
            <span>{formatDate(data.documentDate) || '-'}</span>
          </div>
          {data.validUntilOrDueDate && (
            <div className="flex items-center text-gray-600 text-[11px] pt-0.5">
              <span className="font-bold mr-1">{isInvoice ? 'Due Date :' : 'Valid Until :'}</span>
              <span>{formatDate(data.validUntilOrDueDate)}</span>
            </div>
          )}
        </div>

        {/* Right: Place Of Supply */}
        <div className="p-2 flex items-start">
          <span className="font-bold mr-2">Place Of Supply :</span>
          <span className="font-semibold text-gray-900">{placeOfSupply}</span>
        </div>
      </div>
    </div>
  );
}

