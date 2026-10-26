import { useEffect, useState } from 'react';
import { useParams, useSearchParams } from 'react-router-dom';
import { DocumentShell } from '@/components/documents/template/DocumentShell';
import { mapQuotationToDocument } from '@/components/documents/DocumentPreview';

export function PrintQuotation() {
  const { id } = useParams();
  const [searchParams] = useSearchParams();
  const renderToken = searchParams.get('render_token');
  
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!renderToken) {
      setError('No render token provided');
      return;
    }

    // Direct fetch to backend without normal authentication flow
    // because render_token is the authorization.
    const baseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';
    fetch(`${baseUrl}/render/data?render_token=${renderToken}`)
      .then(res => {
        if (!res.ok) throw new Error('Failed to load render data');
        return res.json();
      })
      .then(json => {
        if (json.type !== 'quotation') throw new Error('Invalid document type');
        
        // Map raw quotation to DocumentData
        const documentData = mapQuotationToDocument(json.document);
        
        // Ensure logo_url is fully qualified if it's a relative path
        if (json.company?.logo_url && json.company.logo_url.startsWith('/')) {
          const apiOrigin = baseUrl.replace(/\/api\/v1\/?$/, '');
          json.company.logo_url = `${apiOrigin}${json.company.logo_url}`;
        }

        // Inject company and customer directly from render data
        const enrichedData = {
          ...documentData,
          company: json.company,
          customer: json.customer || documentData.customer,
          placeOfSupply: documentData.placeOfSupply || json.customer?.billing_state || json.customer?.state || json.company?.state || undefined,
          terms: documentData.terms || json.company?.quotation_terms_and_conditions || undefined
        };
        
        setData(enrichedData);
      })
      .catch(err => setError(err.message));
  }, [id, renderToken]);

  useEffect(() => {
    if (!data) return;

    let cancelled = false;

    const waitForImagesAndReady = async () => {
      // Allow React to mount DocumentShell into the DOM
      await new Promise(r => setTimeout(r, 100));

      const images = Array.from(document.images);
      await Promise.all(
        images.map(img => {
          if (img.complete && img.naturalHeight !== 0) return Promise.resolve();
          return new Promise(resolve => {
            img.addEventListener('load', resolve, { once: true });
            img.addEventListener('error', resolve, { once: true });
          });
        })
      );

      if (document.fonts) {
        await document.fonts.ready;
      }

      if (!cancelled && !document.getElementById('pdf-render-ready')) {
        const signalEl = document.createElement('div');
        signalEl.id = 'pdf-render-ready';
        signalEl.style.display = 'none';
        document.body.appendChild(signalEl);
      }
    };

    waitForImagesAndReady();

    return () => {
      cancelled = true;
    };
  }, [data]);

  if (error) {
    return <div className="p-8 text-red-500">Error: {error}</div>;
  }

  if (!data) {
    return <div className="p-8">Loading print view...</div>;
  }

  // Pure document rendering. No app shell, no navigation.
  return (
    <div className="bg-white min-h-screen">
      <DocumentShell data={data} />
    </div>
  );
}
