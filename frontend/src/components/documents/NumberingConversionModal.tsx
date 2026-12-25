import { useState, useEffect } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  AlertCircle,
  Loader2,
  FileText,
  ShieldAlert,
  ArrowRight,
  X,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { companiesApi } from '@/api/companies';
import type {
  NumberingPreviewResponse,
  NumberingApplyResponse,
} from '@/types/company';

interface NumberingConversionModalProps {
  isOpen: boolean;
  onClose: () => void;
  companyId: string;
  documentType: 'invoice' | 'quotation';
  targetFormat: string;
  targetPrefix: string;
  onSuccess: (result: NumberingApplyResponse) => void;
}

export function NumberingConversionModal({
  isOpen,
  onClose,
  companyId,
  documentType,
  targetFormat,
  targetPrefix,
  onSuccess,
}: NumberingConversionModalProps) {
  const [scope, setScope] = useState<'all' | 'drafts_only'>('all');
  const [includeIssued, setIncludeIssued] = useState(false);
  const [confirmAcknowledged, setConfirmAcknowledged] = useState(false);
  const [isLoadingPreview, setIsLoadingPreview] = useState(false);
  const [isApplying, setIsApplying] = useState(false);
  const [previewData, setPreviewData] = useState<NumberingPreviewResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const docTypeName = documentType === 'invoice' ? 'Invoices' : 'Quotations';
  const docSingleName = documentType === 'invoice' ? 'Invoice' : 'Quotation';

  useEffect(() => {
    if (isOpen && companyId) {
      loadPreview();
    } else {
      setPreviewData(null);
      setError(null);
      setConfirmAcknowledged(false);
      setIncludeIssued(false);
    }
  }, [isOpen, companyId, documentType, targetFormat, targetPrefix, scope]);

  const loadPreview = async () => {
    setIsLoadingPreview(true);
    setError(null);
    try {
      const data = await companiesApi.previewNumberingConversion(companyId, {
        document_type: documentType,
        target_format: targetFormat,
        target_prefix: targetPrefix,
        scope,
      });
      setPreviewData(data);
    } catch (err: any) {
      console.error('Failed to load numbering preview:', err);
      setError(err?.response?.data?.detail || err.message || 'Failed to load preview');
    } finally {
      setIsLoadingPreview(false);
    }
  };

  const handleApply = async () => {
    if (scope === 'all' && previewData && previewData.issued_count > 0 && !includeIssued) {
      alert('Please check the acknowledgment box to confirm applying the format to issued documents.');
      return;
    }

    if (includeIssued && !confirmAcknowledged) {
      alert('Please check the statutory acknowledgment box before proceeding.');
      return;
    }

    setIsApplying(true);
    setError(null);
    try {
      const result = await companiesApi.applyNumberingConversion(companyId, {
        document_type: documentType,
        target_format: targetFormat,
        target_prefix: targetPrefix,
        scope,
        include_issued: includeIssued,
        confirm: true,
      });
      onSuccess(result);
      onClose();
    } catch (err: any) {
      console.error('Failed to apply numbering conversion:', err);
      setError(err?.response?.data?.detail || err.message || 'Failed to apply numbering conversion');
    } finally {
      setIsApplying(false);
    }
  };

  if (!isOpen) return null;

  const eligibleCount = previewData?.items.filter((i) => i.can_convert).length || 0;
  const isSubmitDisabled =
    isApplying ||
    isLoadingPreview ||
    !previewData ||
    previewData.has_conflicts ||
    eligibleCount === 0 ||
    (scope === 'all' && previewData.issued_count > 0 && (!includeIssued || !confirmAcknowledged));

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm overflow-y-auto">
      <div className="bg-white dark:bg-slate-900 rounded-xl shadow-2xl w-full max-w-4xl max-h-[90vh] flex flex-col overflow-hidden border border-gray-200 dark:border-slate-800 animate-in fade-in zoom-in-95 duration-200">
        {/* Header */}
        <div className="px-6 py-4 border-b border-gray-200 dark:border-slate-800 flex justify-between items-center bg-gray-50/50 dark:bg-slate-800/40">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-blue-100 dark:bg-blue-900/40 text-blue-600 dark:text-blue-400 rounded-lg">
              <FileText className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-gray-900 dark:text-white">
                Apply Numbering Format to Existing {docTypeName}
              </h2>
              <p className="text-xs text-gray-500 dark:text-gray-400">
                Target Format: <span className="font-mono font-semibold text-blue-600 dark:text-blue-400">{targetFormat}</span> (Prefix: {targetPrefix})
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            disabled={isApplying}
            className="p-1.5 text-gray-400 hover:text-gray-600 dark:hover:text-gray-200 rounded-md"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 overflow-y-auto space-y-6 flex-1">
          {error && (
            <div className="p-4 bg-red-50 dark:bg-red-900/20 border-l-4 border-red-500 rounded text-sm text-red-700 dark:text-red-300">
              <div className="flex items-center space-x-2 font-semibold">
                <AlertCircle className="h-4 w-4" />
                <span>Conversion Error</span>
              </div>
              <p className="mt-1">{error}</p>
            </div>
          )}

          {/* Scope Selector */}
          <div className="space-y-3">
            <label className="text-xs font-semibold text-gray-700 dark:text-gray-300 uppercase tracking-wider block">
              Conversion Scope
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <label
                className={`flex items-start p-3.5 border rounded-lg cursor-pointer transition-colors ${
                  scope === 'all'
                    ? 'border-blue-500 bg-blue-50/40 dark:bg-blue-900/20 dark:border-blue-600'
                    : 'border-gray-200 dark:border-slate-800 hover:bg-gray-50 dark:hover:bg-slate-800/50'
                }`}
              >
                <input
                  type="radio"
                  name="numbering_scope"
                  value="all"
                  checked={scope === 'all'}
                  onChange={() => setScope('all')}
                  className="mt-1 text-blue-600 focus:ring-blue-500"
                />
                <div className="ml-3">
                  <span className="block text-sm font-semibold text-gray-900 dark:text-white">
                    All Documents (Drafts & Issued)
                  </span>
                  <span className="block text-xs text-gray-500 dark:text-gray-400 mt-0.5">
                    Renumber all historical {docTypeName.toLowerCase()} while maintaining sequence integrity.
                  </span>
                </div>
              </label>

              <label
                className={`flex items-start p-3.5 border rounded-lg cursor-pointer transition-colors ${
                  scope === 'drafts_only'
                    ? 'border-blue-500 bg-blue-50/40 dark:bg-blue-900/20 dark:border-blue-600'
                    : 'border-gray-200 dark:border-slate-800 hover:bg-gray-50 dark:hover:bg-slate-800/50'
                }`}
              >
                <input
                  type="radio"
                  name="numbering_scope"
                  value="drafts_only"
                  checked={scope === 'drafts_only'}
                  onChange={() => {
                    setScope('drafts_only');
                    setIncludeIssued(false);
                  }}
                  className="mt-1 text-blue-600 focus:ring-blue-500"
                />
                <div className="ml-3">
                  <span className="block text-sm font-semibold text-gray-900 dark:text-white">
                    Draft Documents Only (Recommended)
                  </span>
                  <span className="block text-xs text-gray-500 dark:text-gray-400 mt-0.5">
                    Safe mode: renumber only unissued drafts. All issued documents retain original numbers.
                  </span>
                </div>
              </label>
            </div>
          </div>

          {/* KPI Summary Cards */}
          {isLoadingPreview ? (
            <div className="py-12 flex flex-col items-center justify-center space-y-2 text-gray-500">
              <Loader2 className="h-7 w-7 animate-spin text-blue-600" />
              <span className="text-sm">Analyzing sequence history and checking collisions...</span>
            </div>
          ) : previewData ? (
            <>
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
                <div className="p-3 bg-gray-50 dark:bg-slate-800/60 rounded-lg border border-gray-200 dark:border-slate-800 text-center">
                  <span className="text-xs text-gray-500 dark:text-gray-400 block">Total Records</span>
                  <span className="text-lg font-bold text-gray-900 dark:text-white">{previewData.total_count}</span>
                </div>
                <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg border border-blue-200 dark:border-blue-900/40 text-center">
                  <span className="text-xs text-blue-600 dark:text-blue-400 block">Drafts</span>
                  <span className="text-lg font-bold text-blue-700 dark:text-blue-300">{previewData.draft_count}</span>
                </div>
                <div className="p-3 bg-purple-50 dark:bg-purple-900/20 rounded-lg border border-purple-200 dark:border-purple-900/40 text-center">
                  <span className="text-xs text-purple-600 dark:text-purple-400 block">Issued</span>
                  <span className="text-lg font-bold text-purple-700 dark:text-purple-300">{previewData.issued_count}</span>
                </div>
                <div className="p-3 bg-emerald-50 dark:bg-emerald-900/20 rounded-lg border border-emerald-200 dark:border-emerald-900/40 text-center">
                  <span className="text-xs text-emerald-600 dark:text-emerald-400 block">Eligible to Convert</span>
                  <span className="text-lg font-bold text-emerald-700 dark:text-emerald-300">{eligibleCount}</span>
                </div>
                <div className="p-3 bg-amber-50 dark:bg-amber-900/20 rounded-lg border border-amber-200 dark:border-amber-900/40 text-center">
                  <span className="text-xs text-amber-600 dark:text-amber-400 block">Unconvertible</span>
                  <span className="text-lg font-bold text-amber-700 dark:text-amber-300">{previewData.unconvertible_count}</span>
                </div>
              </div>

              {/* Conflict Alert */}
              {previewData.has_conflicts && (
                <div className="p-4 bg-red-50 dark:bg-red-900/30 border-l-4 border-red-500 rounded-md">
                  <div className="flex items-center space-x-2 text-red-700 dark:text-red-300 font-semibold text-sm">
                    <AlertTriangle className="h-4 w-4" />
                    <span>Sequence Collision Detected</span>
                  </div>
                  <ul className="mt-2 text-xs text-red-600 dark:text-red-400 space-y-1 list-disc pl-5">
                    {previewData.conflict_messages.map((msg, i) => (
                      <li key={i}>{msg}</li>
                    ))}
                  </ul>
                  <p className="mt-2 text-xs text-red-600 dark:text-red-400">
                    Conversion is blocked to prevent duplicate numbers. Please resolve duplicate records before applying.
                  </p>
                </div>
              )}

              {/* Statutory Warning Banner for Issued Documents */}
              {scope === 'all' && previewData.issued_count > 0 && (
                <div className="p-4 bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-700 rounded-lg space-y-3">
                  <div className="flex items-start space-x-3">
                    <ShieldAlert className="h-5 w-5 text-amber-600 dark:text-amber-400 flex-shrink-0 mt-0.5" />
                    <div>
                      <h4 className="text-sm font-bold text-amber-900 dark:text-amber-200">
                        Statutory Compliance & Legal Notice
                      </h4>
                      <p className="text-xs text-amber-800 dark:text-amber-300 mt-1 leading-relaxed">
                        You have selected to renumber <strong>{previewData.issued_count} issued {docSingleName.toLowerCase()}(s)</strong>.
                        Issued documents may have already been shared with customers or reported in accounting/GST returns.
                        Database links, payments, and tax amounts will remain 100% intact, and an immutable audit log will be created.
                      </p>
                    </div>
                  </div>

                  <div className="pt-2 border-t border-amber-200 dark:border-amber-800/60 space-y-2">
                    <label className="flex items-start space-x-2.5 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={includeIssued}
                        onChange={(e) => setIncludeIssued(e.target.checked)}
                        className="mt-0.5 h-4 w-4 text-blue-600 rounded border-amber-300 focus:ring-blue-500"
                      />
                      <span className="text-xs font-semibold text-amber-900 dark:text-amber-200">
                        Include issued documents in this conversion
                      </span>
                    </label>

                    {includeIssued && (
                      <label className="flex items-start space-x-2.5 cursor-pointer pl-6">
                        <input
                          type="checkbox"
                          checked={confirmAcknowledged}
                          onChange={(e) => setConfirmAcknowledged(e.target.checked)}
                          className="mt-0.5 h-4 w-4 text-blue-600 rounded border-amber-300 focus:ring-blue-500"
                        />
                        <span className="text-xs text-amber-800 dark:text-amber-300">
                          I explicitly authorize renumbering issued documents and understand the audit trail requirements.
                        </span>
                      </label>
                    )}
                  </div>
                </div>
              )}

              {/* Impact Preview Table */}
              <div className="space-y-2">
                <div className="flex justify-between items-center">
                  <label className="text-xs font-semibold text-gray-700 dark:text-gray-300 uppercase tracking-wider">
                    Detailed Document Impact Table
                  </label>
                  <span className="text-xs text-gray-500">
                    Showing {previewData.items.length} records
                  </span>
                </div>

                <div className="border border-gray-200 dark:border-slate-800 rounded-lg overflow-hidden max-h-60 overflow-y-auto">
                  <table className="min-w-full divide-y divide-gray-200 dark:divide-slate-800 text-left text-xs">
                    <thead className="bg-gray-50 dark:bg-slate-800 sticky top-0 z-10">
                      <tr>
                        <th className="px-3.5 py-2 font-medium text-gray-500 dark:text-gray-400">Current Number</th>
                        <th className="px-3.5 py-2 font-medium text-gray-500 dark:text-gray-400">Proposed Number</th>
                        <th className="px-3.5 py-2 font-medium text-gray-500 dark:text-gray-400">Date</th>
                        <th className="px-3.5 py-2 font-medium text-gray-500 dark:text-gray-400">Seq</th>
                        <th className="px-3.5 py-2 font-medium text-gray-500 dark:text-gray-400">Status</th>
                        <th className="px-3.5 py-2 font-medium text-gray-500 dark:text-gray-400">Conversion Eligibility</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100 dark:divide-slate-800 bg-white dark:bg-slate-900">
                      {previewData.items.length === 0 ? (
                        <tr>
                          <td colSpan={6} className="px-3.5 py-4 text-center text-gray-500">
                            No documents found matching the selected scope.
                          </td>
                        </tr>
                      ) : (
                        previewData.items.map((item) => (
                          <tr key={item.id} className="hover:bg-gray-50/50 dark:hover:bg-slate-800/40">
                            <td className="px-3.5 py-2 font-mono font-medium text-gray-900 dark:text-white">
                              {item.current_number}
                            </td>
                            <td className="px-3.5 py-2 font-mono font-semibold">
                              {item.proposed_number ? (
                                <span className="text-blue-600 dark:text-blue-400 flex items-center space-x-1">
                                  <span>{item.proposed_number}</span>
                                </span>
                              ) : (
                                <span className="text-gray-400 italic">Unchanged</span>
                              )}
                            </td>
                            <td className="px-3.5 py-2 text-gray-500">{item.document_date || '—'}</td>
                            <td className="px-3.5 py-2 font-mono text-gray-700 dark:text-gray-300">
                              {item.sequence !== null && item.sequence !== undefined ? item.sequence : '—'}
                            </td>
                            <td className="px-3.5 py-2">
                              <span
                                className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold uppercase ${
                                  item.is_draft
                                    ? 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300'
                                    : 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300'
                                }`}
                              >
                                {item.status}
                              </span>
                            </td>
                            <td className="px-3.5 py-2">
                              {item.can_convert ? (
                                <span className="inline-flex items-center text-emerald-600 dark:text-emerald-400 font-medium">
                                  <CheckCircle2 className="h-3.5 w-3.5 mr-1" />
                                  Eligible
                                </span>
                              ) : (
                                <span className="inline-flex items-center text-amber-600 dark:text-amber-400" title={item.reason || ''}>
                                  <AlertCircle className="h-3.5 w-3.5 mr-1" />
                                  {item.reason || 'Skipped'}
                                </span>
                              )}
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          ) : null}
        </div>

        {/* Footer */}
        <div className="px-6 py-4 bg-gray-50 dark:bg-slate-800/50 border-t border-gray-200 dark:border-slate-800 flex justify-between items-center">
          <Button variant="outline" onClick={onClose} disabled={isApplying}>
            Cancel
          </Button>
          <Button
            onClick={handleApply}
            disabled={isSubmitDisabled}
            className="flex items-center space-x-2 bg-blue-600 hover:bg-blue-700 text-white"
          >
            {isApplying ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
                <span>Applying Conversion...</span>
              </>
            ) : (
              <>
                <span>Apply Conversion ({eligibleCount} records)</span>
                <ArrowRight className="h-4 w-4 ml-1" />
              </>
            )}
          </Button>
        </div>
      </div>
    </div>
  );
}
