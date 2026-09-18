
import type { DocumentData } from './types';

interface SignatureSectionProps {
  data: DocumentData;
}

export function SignatureSection({ data }: SignatureSectionProps) {
  const companyName = data.company?.name || 'Company Name';

  return (
    <div className="mt-12 mb-8 flex justify-end print:break-inside-avoid">
      <div className="flex flex-col items-center w-64">
        <div className="text-sm text-gray-600 mb-[120px]">
          For <span className="font-bold">{companyName}</span>
        </div>
        
        {/* Visual Line for Signature */}
        <div className="w-full border-t border-gray-400"></div>
        <div className="text-xs font-semibold text-gray-500 mt-2 uppercase tracking-wide">
          Authorized Signatory
        </div>
      </div>
    </div>
  );
}
