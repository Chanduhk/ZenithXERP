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

  return (
    <div className="flex justify-between items-start pb-4 border-b-2 border-gray-800">
      {/* LEFT: Logo */}
      <div className="w-1/2 flex flex-col justify-center">
        {logoUrl ? (
          <img 
            src={logoUrl} 
            alt={`${company?.name || 'Company'} Logo`} 
            className="max-h-20 object-contain object-left" 
            onError={(e) => {
              // Fallback if image fails to load
              (e.target as HTMLImageElement).style.display = 'none';
              const fallback = document.getElementById('logo-text-fallback');
              if (fallback) fallback.style.display = 'block';
            }}
          />
        ) : null}
        
        {/* Fallback displayed if no logo provided OR if image fails to load */}
        <div 
          id="logo-text-fallback" 
          className="text-2xl font-bold text-gray-800 tracking-tight"
          style={{ display: logoUrl ? 'none' : 'block' }}
        >
          {company?.name || 'Company Name'}
        </div>
      </div>

      {/* RIGHT: Company Name and Tagline */}
      <div className="w-1/2 text-right flex flex-col justify-center items-end">
        <h1 className="text-2xl font-bold text-gray-900 uppercase tracking-wide">
          {company?.name || 'Company Name'}
        </h1>
        {company?.tagline && (
          <p className="text-xs text-gray-500 font-medium tracking-wide mt-0.5">
            {company.tagline}
          </p>
        )}
        {/* Optional legal name if different from company name */}
        {company?.legal_name && company.legal_name !== company.name && (
          <p className="text-sm text-gray-500">{company.legal_name}</p>
        )}
      </div>
    </div>
  );
}
