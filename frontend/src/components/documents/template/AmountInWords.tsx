
import { numberToWords } from './utils';

interface AmountInWordsProps {
  amountInWords?: string;
  grandTotal: number;
}

export function AmountInWords({ amountInWords, grandTotal }: AmountInWordsProps) {
  // If the backend provided amount in words, use it, otherwise generate it on the fly
  const words = amountInWords || numberToWords(grandTotal || 0);

  return (
    <div className="mb-6">
      <div className="text-sm font-semibold text-gray-800">
        Amount in Words:
      </div>
      <div className="text-sm text-gray-700 italic mt-1 capitalize">
        {words}
      </div>
    </div>
  );
}
