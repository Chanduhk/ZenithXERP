import type { CompanyInfo } from './types';

interface TermsSectionProps {
  terms?: string;
  notes?: string;
  company?: CompanyInfo;
}

export function TermsSection({ terms, notes, company }: TermsSectionProps) {
  const hasBankDetails = company && (company.bank_name || company.bank_branch || company.account_number || company.ifsc_code || company.upi_id);
  const hasTermsOrNotes = !!(terms || notes);

  if (!hasBankDetails && !hasTermsOrNotes) return null;

  return (
    <div className="mb-6 pt-2 flex flex-col sm:flex-row gap-6 print:flex-row print:break-inside-avoid">
      {/* Left side: Bank Details */}
      {hasBankDetails ? (
        <div className="flex-1 border border-gray-200 rounded-md p-3">
          <h4 className="text-sm font-bold text-gray-800 mb-2">Bank Details</h4>
          <div className="text-sm text-gray-700 space-y-1">
            {company.bank_name && (
              <div className="flex gap-2">
                <span className="w-24 flex-shrink-0 text-gray-500 font-medium">Bank Name:</span>
                <span className="font-medium break-words">{company.bank_name}</span>
              </div>
            )}
            {company.account_number && (
              <div className="flex gap-2">
                <span className="w-24 flex-shrink-0 text-gray-500 font-medium">Account No:</span>
                <span className="font-medium break-words">{company.account_number}</span>
              </div>
            )}
            {company.ifsc_code && (
              <div className="flex gap-2">
                <span className="w-24 flex-shrink-0 text-gray-500 font-medium">IFSC:</span>
                <span className="font-medium break-words">{company.ifsc_code}</span>
              </div>
            )}
            {company.bank_branch && (
              <div className="flex gap-2">
                <span className="w-24 flex-shrink-0 text-gray-500 font-medium">Branch:</span>
                <span className="font-medium break-words">{company.bank_branch}</span>
              </div>
            )}
            {company.upi_id && (
              <div className="flex gap-2">
                <span className="w-24 flex-shrink-0 text-gray-500 font-medium">UPI ID:</span>
                <span className="font-medium break-words">{company.upi_id}</span>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="flex-1 hidden sm:block print:block"></div>
      )}

      {/* Right side: Terms & Conditions */}
      {hasTermsOrNotes && (
        <div className="flex-1">
          {notes && (
            <div className="mb-4">
              <h4 className="text-sm font-bold text-gray-800 mb-1">Notes:</h4>
              <div className="text-sm text-gray-700 whitespace-pre-wrap">
                {notes}
              </div>
            </div>
          )}
          
          {terms && (
            <div>
              <h4 className="text-sm font-bold text-gray-800 mb-1">Terms & Conditions:</h4>
              <div className="text-sm text-gray-700 whitespace-pre-wrap">
                {terms}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
