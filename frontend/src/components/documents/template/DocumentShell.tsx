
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
 * Provides the A4 strict geometry (210mm x 297mm) and 
 * coordinates the 10 strictly vertically ordered sections.
 */
export function DocumentShell({ data }: DocumentShellProps) {
  return (
    <div className="w-full flex justify-center bg-gray-100 py-8 print:block print:bg-white print:py-0">
      {/* A4 Container */}
      <div 
        id="canonical-document-root"
        className="bg-white shadow-xl print:shadow-none relative overflow-hidden"
        style={{
          width: '210mm',
          minHeight: '297mm',
          padding: '15mm', // Internal A4 margins
          boxSizing: 'border-box',
          margin: '0 auto'
        }}
      >
        <table className="w-full border-collapse border-spacing-0">
          <thead className="print:table-header-group">
            <tr>
              <td className="p-0 border-0">
                <div className="mb-4">
                  <DocumentHeader data={data} />
                </div>
              </td>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="p-0 border-0">
                <CompanyCustomerSection data={data} />
              </td>
            </tr>
            <tr>
              <td className="p-0 border-0">
                <DocumentMeta data={data} />
              </td>
            </tr>
            <tr>
              <td className="p-0 border-0">
                <ItemsTable items={data.items} />
              </td>
            </tr>
            <tr>
              <td className="p-0 border-0">
                <TotalsSection data={data} />
              </td>
            </tr>
            <tr>
              <td className="p-0 border-0">
                <AmountInWords amountInWords={data.amountInWords} grandTotal={data.grandTotal} />
              </td>
            </tr>
            <tr>
              <td className="p-0 border-0">
                <PaymentSection data={data} />
              </td>
            </tr>
            <tr>
              <td className="p-0 border-0">
                <TermsSection terms={data.terms} notes={data.notes} company={data.company} />
              </td>
            </tr>
            <tr>
              <td className="p-0 border-0">
                <SignatureSection data={data} />
              </td>
            </tr>
            <tr>
              <td className="p-0 border-0">
                <DocumentFooter data={data} />
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <style dangerouslySetInnerHTML={{__html: `
        @media print {
          @page {
            size: A4 portrait;
            margin: 15mm;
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
