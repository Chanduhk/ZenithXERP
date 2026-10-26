
import type { DocumentData } from './types';

interface SignatureSectionProps {
  data: DocumentData;
}

export function SignatureSection({ data }: SignatureSectionProps) {
  const companyName = data?.company?.name;

  return (
    <div className="mt-14 text-center print:break-inside-avoid">
      <div className="h-10 flex items-end justify-center">
        {companyName && (
          <span className="text-[11px] text-gray-500 font-medium">For {companyName}</span>
        )}
      </div>
      <div className="w-full border-t border-gray-400 pt-1 text-xs font-semibold text-gray-800">
        Authorized Signature
      </div>
    </div>
  );
}


