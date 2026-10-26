


import type { DocumentData } from './types';

interface DocumentFooterProps {
  data?: DocumentData;
}

export function DocumentFooter({ data }: DocumentFooterProps) {
  if (!data?.company?.thank_you_message) return null;

  return (
    <div className="mt-6 pt-4 border-t border-gray-200 flex flex-col items-center justify-center text-center text-[11px] text-gray-500 italic print:break-inside-avoid">
      <p className="font-medium">{data.company.thank_you_message}</p>
    </div>
  );
}

