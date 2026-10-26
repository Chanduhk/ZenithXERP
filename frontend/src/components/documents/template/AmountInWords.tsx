
import { numberToWords } from './utils';

interface AmountInWordsProps {
  amountInWords?: string;
  grandTotal: number;
}

export function AmountInWords({ amountInWords, grandTotal }: AmountInWordsProps) {
  let words = amountInWords || numberToWords(grandTotal || 0);
  if (amountInWords && !amountInWords.toLowerCase().startsWith('indian rupee')) {
    words = `Indian Rupee ${amountInWords}`;
  }

  return (
    <div className="mb-2.5">
      <div className="text-xs font-bold text-gray-900">
        Total In Words
      </div>
      <div className="text-xs text-gray-800 font-medium italic mt-0.5 leading-tight">
        {words}
      </div>
    </div>
  );
}

