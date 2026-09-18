
import type { DocumentData } from './types';
import { formatDate } from './utils';

interface DocumentMetaProps {
  data: DocumentData;
}

export function DocumentMeta({ data }: DocumentMetaProps) {
  const isInvoice = data.type === 'invoice';
  
  // Decide the document title
  let docTitle = 'DOCUMENT';
  if (isInvoice) {
    // We could make this dynamic based on invoice_type (e.g. TAX INVOICE vs PROFORMA)
    // but the raw data isn't typed for that strictly in DocumentData, so we check if it exists in raw
    docTitle = data.raw?.invoice_type === 'proforma' ? 'PROFORMA INVOICE' : 'TAX INVOICE';
  } else {
    docTitle = 'QUOTATION';
  }

  return (
    <div className="mt-8 mb-6 border-t border-b border-gray-200 py-4">
      {/* Title */}
      <h2 className="text-2xl font-black text-gray-900 tracking-widest text-center mb-6">
        {docTitle}
      </h2>

      {/* Meta Grid */}
      <div className="grid grid-cols-3 gap-6 text-sm">
        {/* Number */}
        <div className="flex flex-col">
          <span className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-1">
            {isInvoice ? 'Invoice No.' : 'Quotation No.'}
          </span>
          <span className="font-semibold text-gray-900 break-words">
            {data.documentNumber}
          </span>
        </div>

        {/* Date */}
        <div className="flex flex-col">
          <span className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-1">
            {isInvoice ? 'Invoice Date' : 'Date'}
          </span>
          <span className="font-semibold text-gray-900">
            {formatDate(data.documentDate) || '-'}
          </span>
        </div>

        {/* Due Date / Valid Until */}
        <div className="flex flex-col">
          <span className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-1">
            {isInvoice ? 'Due Date' : 'Valid Until'}
          </span>
          <span className="font-semibold text-gray-900">
            {formatDate(data.validUntilOrDueDate) || '-'}
          </span>
        </div>
      </div>
    </div>
  );
}
