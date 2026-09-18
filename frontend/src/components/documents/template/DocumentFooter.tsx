

import type { DocumentData } from './types';

interface DocumentFooterProps {
  data?: DocumentData;
}

export function DocumentFooter({ data }: DocumentFooterProps) {
  const companyName = data?.company?.name || 'VINYAS EXTERIORS & INTERIORS';

  return (
    <div className="mt-auto pt-8 border-t border-gray-200 flex flex-col items-center justify-center text-center text-xs text-gray-400 print:mt-12">
      <p className="italic text-gray-500 mb-1 font-medium">{data?.company?.thank_you_message || 'Thank you for trusting Vinyas to shape your space.'}</p>
      <p className="italic text-gray-500 mb-1 font-medium">{companyName.toUpperCase()}</p>
    </div>
  );
}
