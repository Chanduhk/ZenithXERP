
import type { DocumentData } from './types';
import { DocumentHeader } from './DocumentHeader';
import { CompanyCustomerSection } from './CompanyCustomerSection';
import { DocumentMeta } from './DocumentMeta';
import { ItemsTable } from './ItemsTable';
import { TotalsSection } from './TotalsSection';
import { AmountInWords } from './AmountInWords';
import { PaymentSection } from './PaymentSection';
import { TermsSection } from './TermsSection';
import { SignatureSection } from './SignatureSection';
import { DocumentFooter } from './DocumentFooter';

interface DocumentShellProps {
  data: DocumentData;
}

/**
 * Canonical Document Shell
 * 
 * Provides A4 geometry and coordinates the reference layout matching QT-000446.pdf.
 */
export function DocumentShell({ data }: DocumentShellProps) {
  return (
    <div className="w-full flex justify-center bg-gray-100 py-6 print:block print:bg-white print:py-0">
      {/* A4 Container */}
      <div 
        id="canonical-document-root"
        className="bg-white shadow-xl print:shadow-none relative"
        style={{
          width: '210mm',
          minHeight: '297mm',
          padding: '12mm 12mm 15mm 12mm', // Internal A4 margins
          boxSizing: 'border-box',
          margin: '0 auto',
          fontFamily: 'Inter, system-ui, -apple-system, sans-serif'
        }}
      >
        {/* 1. Header (Logo + Company Details on Left, Title on Right) */}
        <DocumentHeader data={data} />

        {/* 2. Bordered Document Metadata Grid (# : ..., Date, Place Of Supply) */}
        <DocumentMeta data={data} />

        {/* 3. Dedicated Bordered Bill To Box */}
        <CompanyCustomerSection data={data} />

        {/* 4. Structured Bordered Items Table */}
        <ItemsTable items={data.items} isInterState={data.isInterState} />

        {/* 5. Bottom Two-Column Split Layout */}
        <div className="w-full flex justify-between gap-6 pt-3 print:pt-3">
          {/* LEFT COLUMN: Total In Words, Notes, Account Details, Payment Info, Terms */}
          <div className="w-[58%] flex flex-col">
            <AmountInWords amountInWords={data.amountInWords} grandTotal={data.grandTotal} />
            <PaymentSection data={data} />
            <TermsSection terms={data.terms} notes={data.notes} company={data.company} />
          </div>

          {/* RIGHT COLUMN: Totals Summary Box + Authorized Signature */}
          <div className="w-[42%] flex flex-col items-end print:break-inside-avoid">
            <TotalsSection data={data} />
            <div className="w-full">
              <SignatureSection data={data} />
            </div>
          </div>
        </div>

        {/* Optional Company Thank-You Footer */}
        <DocumentFooter data={data} />

        {/* Browser Preview Page Number (Hidden on Print because @page counter prints natively) */}
        <div className="print:hidden text-right text-[11px] text-gray-400 mt-8">
          1
        </div>
      </div>

      <style dangerouslySetInnerHTML={{__html: `
        @media print {
          @page {
            size: A4 portrait;
            margin: 12mm 12mm 15mm 12mm;
            @bottom-right {
              content: counter(page);
              font-size: 9pt;
              font-family: inherit;
              color: #555;
            }
          }
          body {
            background: white;
            -webkit-print-color-adjust: exact;
            print-color-adjust: exact;
          }
          #canonical-document-root {
            width: 100% !important;
            max-width: 210mm !important;
            min-height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            box-sizing: border-box !important;
            box-shadow: none !important;
            overflow: visible !important;
          }
          thead {
            display: table-header-group;
          }
          tr {
            break-inside: avoid;
            page-break-inside: avoid;
          }
        }
      `}} />
    </div>
  );
}

