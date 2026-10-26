import { useState, useEffect } from 'react';
import type { DocumentData } from './types';

interface DocumentHeaderProps {
  data: DocumentData;
}

const resolveUrl = (url?: string | null): string | null => {
  if (!url) return null;
  if (url.startsWith('/')) {
    const baseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';
    return `${baseUrl.replace(/\/api\/v1\/?$/, '')}${url}`;
  }
  return url;
};

export function DocumentHeader({ data }: DocumentHeaderProps) {
  const company = data.company;
  const [logoUrl, setLogoUrl] = useState<string | null>(() => resolveUrl(company?.logo_url));

  useEffect(() => {
    let currentUrl: string | null = null;
    if (company?.logo_url) {
      setLogoUrl(resolveUrl(company.logo_url));
    } else if (company?.id && company?.logo_path) {

      import('@/api/client').then(({ apiClient }) => {
        apiClient.get(`/companies/${company.id}/logo`, { responseType: 'blob' })
          .then(response => {
            currentUrl = URL.createObjectURL(response.data);
            setLogoUrl(currentUrl);
          })
          .catch(err => console.error("Failed to fetch document logo", err));
      });
    } else {
      setLogoUrl(null);
    }

    return () => {
      if (currentUrl) {
        URL.revokeObjectURL(currentUrl);
      }
    };
  }, [company?.id, company?.logo_path, company?.logo_url]);

  const docTitle = data.documentTitle || (data.type === 'invoice' ? 'TAX INVOICE' : 'QUOTE');

  return (
    <div className="flex justify-between items-start pb-4">
      {/* LEFT: Company Contact Details */}
      <div className="flex flex-col text-xs text-gray-700 leading-snug max-w-[50%]">
        <div className="font-bold text-gray-900 text-sm mb-0.5">
          {company?.name || 'Company Name'}
        </div>
        {company?.address_line1 && <div>{company.address_line1}</div>}
        {company?.address_line2 && <div>{company.address_line2}</div>}
        {(company as any)?.address && !company?.address_line1 && (
          <div className="whitespace-pre-line">{(company as any).address}</div>
        )}
        {(company?.city || company?.state || company?.pincode) && (
          <div>
            {[company.city, company.state, company.pincode].filter(Boolean).join(', ')}
          </div>
        )}
        {company?.country && <div>{company.country}</div>}
        {(company?.gstin || (company as any)?.tax_id) && (
          <div className="font-semibold text-gray-800 mt-0.5">
            GSTIN {company?.gstin || (company as any)?.tax_id}
          </div>
        )}
        {company?.phone && <div>{company.phone}</div>}
        {company?.email && <div>{company.email}</div>}
        {company?.website && <div>{company.website}</div>}
      </div>

      {/* RIGHT: Logo, Company Name, Tagline, Dynamic Document Title */}
      <div className="text-right flex flex-col items-end pt-0 max-w-[50%]">
        {logoUrl && (
          <div className="mb-1.5 flex justify-end">
            <img
              src={logoUrl}
              alt={`${company?.name || 'Company'} Logo`}
              className="max-h-16 max-w-[150px] object-contain object-right"
              onError={(e) => {
                (e.target as HTMLImageElement).style.display = 'none';
              }}
            />
          </div>
        )}

        {company?.name && (
          <div className="font-extrabold text-gray-900 text-md tracking-wide uppercase leading-tight">
            {company.name.toUpperCase()}
          </div>
        )}

        {company?.tagline && (
          <div className="text-[11px] text-gray-500 italic mt-0.5 leading-tight">
            {company.tagline}
          </div>
        )}

        <h1 className="text-1.5xl font-bold text-gray-900 uppercase tracking-tight mt-1.5">
          {docTitle}
        </h1>
      </div>
    </div>
  );
}

