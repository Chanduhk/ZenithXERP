import type { CompanyInfo } from './types';

interface TermsSectionProps {
  terms?: string;
  notes?: string;
  company?: CompanyInfo;
}

export function TermsSection({ terms, notes, company }: TermsSectionProps) {
  const hasBankDetails = Boolean(company && (company.bank_name || company.account_number || company.ifsc_code));

  return (
    <div className="space-y-3 text-xs text-gray-800">
      {/* Notes */}
      {notes && (
        <div>
          <div className="font-bold text-gray-900 mb-0.5">Notes</div>
          <div className="text-gray-700 whitespace-pre-wrap leading-tight">{notes}</div>
        </div>
      )}

      {/* Account Details */}
      {hasBankDetails && (
        <div className="space-y-0.5 text-[11px] leading-tight">
          <div className="font-bold text-gray-900 text-xs mb-1">Account Details:</div>
          {company?.bank_name && (
            <div className="flex">
              <span className="font-semibold text-gray-700 w-24">BANK :</span>
              <span className="font-semibold text-gray-900">{company.bank_name.toUpperCase()}</span>
            </div>
          )}
          {company && (
            <div className="flex">
              <span className="font-semibold text-gray-700 w-24">NAME :</span>
              <span className="font-semibold text-gray-900">{(company.legal_name || company.name).toUpperCase()}</span>
            </div>
          )}
          <div className="flex">
            <span className="font-semibold text-gray-700 w-24">TYPE :</span>
            <span className="font-semibold text-gray-900">{(company?.account_type || 'CURRENT ACCOUNT').toUpperCase()}</span>
          </div>
          {company?.account_number && (
            <div className="flex">
              <span className="font-semibold text-gray-700 w-24">A/C NUMBER :</span>
              <span className="font-semibold text-gray-900">{company.account_number}</span>
            </div>
          )}
          {company?.ifsc_code && (
            <div className="flex">
              <span className="font-semibold text-gray-700 w-24">IFSC :</span>
              <span className="font-semibold text-gray-900">{company.ifsc_code}</span>
            </div>
          )}
          {company?.bank_branch && (
            <div className="flex">
              <span className="font-semibold text-gray-700 w-24">BRANCH :</span>
              <span className="font-semibold text-gray-900">{company.bank_branch.toUpperCase()}</span>
            </div>
          )}
          {company?.upi_id && (
            <div className="flex">
              <span className="font-semibold text-gray-700 w-24">UPI ID :</span>
              <span className="font-semibold text-gray-900">{company.upi_id}</span>
            </div>
          )}
        </div>
      )}

      {/* Terms & Conditions */}
      {terms && (
        <div className="pt-1">
          <div className="font-bold text-gray-900 text-xs mb-1">Terms & Conditions</div>
          <div className="text-[11px] text-gray-700 whitespace-pre-wrap leading-relaxed">
            {terms}
          </div>
        </div>
      )}
    </div>
  );
}

