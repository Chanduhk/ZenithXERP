import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { backupsApi } from '@/api/backups';
import type { BackupMetadata, BackupSettingsUpdate } from '@/api/backups';
import { format } from 'date-fns';
import { formatBytes } from '@/lib/utils';
import { 
  HardDrive, 
  AlertTriangle, 
  RefreshCw, 
  CheckCircle, 
  XCircle, 
  RotateCcw, 
  Trash2, 
  Calendar, 
  ShieldCheck, 
  X 
} from 'lucide-react';

export default function BackupSettingsPage() {
  const queryClient = useQueryClient();
  const [restoreDialogOpen, setRestoreDialogOpen] = useState(false);
  const [selectedBackup, setSelectedBackup] = useState<BackupMetadata | null>(null);
  const [confirmationText, setConfirmationText] = useState('');
  const [feedbackMessage, setFeedbackMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  // Fetch data
  const { data: settings, isLoading: loadingSettings } = useQuery({
    queryKey: ['backupSettings'],
    queryFn: backupsApi.getSettings
  });

  const { data: backups, isLoading: loadingBackups } = useQuery({
    queryKey: ['backups'],
    queryFn: backupsApi.getBackups
  });

  // Helper for message timeout
  const showMessage = (type: 'success' | 'error', text: string) => {
    setFeedbackMessage({ type, text });
    setTimeout(() => {
      setFeedbackMessage((current) => (current?.text === text ? null : current));
    }, 6000);
  };

  // Mutations
  const updateSettingsMut = useMutation({
    mutationFn: (data: BackupSettingsUpdate) => backupsApi.updateSettings(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['backupSettings'] });
      showMessage('success', 'Backup settings updated successfully.');
    },
    onError: (err: any) => {
      showMessage('error', err.response?.data?.detail || 'Failed to update backup settings.');
    }
  });

  const createBackupMut = useMutation({
    mutationFn: backupsApi.createBackup,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['backups'] });
      showMessage('success', 'New manual backup snapshot created successfully.');
    },
    onError: (err: any) => {
      showMessage('error', err.response?.data?.detail || 'Failed to create backup snapshot.');
    }
  });

  const deleteBackupMut = useMutation({
    mutationFn: backupsApi.deleteBackup,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['backups'] });
      showMessage('success', 'Backup file deleted.');
    },
    onError: (err: any) => {
      showMessage('error', err.response?.data?.detail || 'Failed to delete backup file.');
    }
  });

  const restoreBackupMut = useMutation({
    mutationFn: backupsApi.restoreBackup,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['backups'] });
      setRestoreDialogOpen(false);
      showMessage('success', 'Database restored successfully! Reloading application...');
      setTimeout(() => window.location.reload(), 2500);
    },
    onError: (err: any) => {
      showMessage('error', err.response?.data?.detail || 'Failed to restore backup.');
    }
  });

  const handleRestoreClick = (backup: BackupMetadata) => {
    setSelectedBackup(backup);
    setConfirmationText('');
    setRestoreDialogOpen(true);
  };

  const handleRestoreConfirm = () => {
    if (selectedBackup && confirmationText.trim() === 'RESTORE') {
      restoreBackupMut.mutate(selectedBackup.filename);
    }
  };

  const renderBackupTypeBadge = (type: string) => {
    switch (type) {
      case 'manual':
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-300">
            Manual
          </span>
        );
      case 'automatic':
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-300">
            Automatic
          </span>
        );
      case 'pre_restore':
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300">
            Pre-Restore
          </span>
        );
      case 'migration':
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-purple-100 text-purple-800 dark:bg-purple-900/40 dark:text-purple-300">
            Migration
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-gray-800 dark:bg-slate-700 dark:text-gray-300">
            {type}
          </span>
        );
    }
  };

  return (
    <div className="max-w-5xl space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-gray-900 dark:text-white">Backup & Restore</h1>
        <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
          Safeguard your enterprise database, schedule automated snapshots, and manage disaster recovery.
        </p>
      </div>

      {/* Global Feedback Banner */}
      {feedbackMessage && (
        <div
          className={`p-4 rounded-lg flex items-center justify-between transition-all ${
            feedbackMessage.type === 'success'
              ? 'bg-green-50 border border-green-200 text-green-800 dark:bg-green-900/30 dark:border-green-800 dark:text-green-200'
              : 'bg-red-50 border border-red-200 text-red-800 dark:bg-red-900/30 dark:border-red-800 dark:text-red-200'
          }`}
        >
          <div className="flex items-center gap-2">
            {feedbackMessage.type === 'success' ? <CheckCircle size={18} /> : <AlertTriangle size={18} />}
            <span className="text-sm font-medium">{feedbackMessage.text}</span>
          </div>
          <button
            onClick={() => setFeedbackMessage(null)}
            className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-200"
          >
            <X size={16} />
          </button>
        </div>
      )}

      {/* Grid: Settings and Actions */}
      <div className="grid gap-6 md:grid-cols-2">
        {/* Settings Card */}
        <div className="bg-white dark:bg-slate-800 rounded-lg shadow-sm border border-gray-200 dark:border-slate-700 p-6 space-y-5">
          <div className="flex items-center gap-2 border-b border-gray-100 dark:border-slate-700 pb-3">
            <HardDrive className="h-5 w-5 text-blue-600 dark:text-blue-400" />
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Automated Backup Settings</h2>
          </div>

          {loadingSettings ? (
            <div className="text-sm text-gray-500 dark:text-gray-400 py-4 flex items-center gap-2">
              <RefreshCw className="animate-spin h-4 w-4" /> Loading settings...
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <label className="block text-sm font-medium text-gray-900 dark:text-white">Automatic Backups</label>
                  <p className="text-xs text-gray-500 dark:text-gray-400">
                    Schedule background snapshots on a periodic basis.
                  </p>
                </div>
                <input
                  type="checkbox"
                  checked={settings?.automatic_backup_enabled ?? true}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                    updateSettingsMut.mutate({ automatic_backup_enabled: e.target.checked })
                  }
                  className="h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-900 dark:text-white mb-1">
                  Schedule Frequency
                </label>
                <select
                  disabled={!settings?.automatic_backup_enabled}
                  value={settings?.frequency || 'daily'}
                  onChange={(e: React.ChangeEvent<HTMLSelectElement>) =>
                    updateSettingsMut.mutate({ frequency: e.target.value as 'daily' | 'weekly' })
                  }
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm shadow-sm dark:bg-slate-900 dark:border-slate-700 dark:text-white disabled:opacity-50"
                >
                  <option value="daily">Daily</option>
                  <option value="weekly">Weekly</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-900 dark:text-white mb-1">
                  Retention Count
                </label>
                <Input
                  type="number"
                  min={1}
                  max={30}
                  disabled={!settings?.automatic_backup_enabled}
                  value={settings?.retention_count || 7}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) => {
                    const val = parseInt(e.target.value, 10);
                    if (!isNaN(val)) updateSettingsMut.mutate({ retention_count: val });
                  }}
                  className="w-full"
                />
                <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                  Number of automatic backups retained before older ones are pruned.
                </p>
              </div>

              <div className="pt-2 border-t border-gray-100 dark:border-slate-700">
                <label className="block text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-1">
                  Storage Directory
                </label>
                <div className="p-2.5 rounded bg-gray-50 dark:bg-slate-900 border border-gray-200 dark:border-slate-700 font-mono text-xs text-gray-600 dark:text-gray-300 break-all select-all">
                  {settings?.backup_location || 'Default backups directory'}
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Status & Quick Actions Card */}
        <div className="bg-white dark:bg-slate-800 rounded-lg shadow-sm border border-gray-200 dark:border-slate-700 p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 border-b border-gray-100 dark:border-slate-700 pb-3 mb-4">
              <ShieldCheck className="h-5 w-5 text-emerald-600 dark:text-emerald-400" />
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Quick Actions & Health</h2>
            </div>
            <p className="text-sm text-gray-600 dark:text-gray-300 leading-relaxed mb-4">
              Manual backups create an immediate, point-in-time snapshot of the active company database using SQLite
              hot backup streaming. Backups are validated with SHA-256 and <code className="text-xs font-mono">PRAGMA quick_check</code>.
            </p>
            <div className="bg-blue-50 dark:bg-blue-900/20 border border-blue-100 dark:border-blue-800 rounded-lg p-3 text-xs text-blue-800 dark:text-blue-300 space-y-1">
              <p className="font-semibold flex items-center gap-1">
                <Calendar size={14} /> Zero Downtime Backups
              </p>
              <p>Active connections and background tasks remain operational during backup generation.</p>
            </div>
          </div>

          <div className="pt-6 border-t border-gray-100 dark:border-slate-700 mt-6 flex items-center justify-between">
            <span className="text-sm text-gray-500 dark:text-gray-400">Ready to snapshot</span>
            <Button
              onClick={() => createBackupMut.mutate()}
              disabled={createBackupMut.isPending}
              className="flex items-center gap-2"
            >
              {createBackupMut.isPending ? <RefreshCw className="animate-spin h-4 w-4" /> : <HardDrive size={16} />}
              Backup Now
            </Button>
          </div>
        </div>
      </div>

      {/* History Table */}
      <div className="bg-white dark:bg-slate-800 rounded-lg shadow-sm border border-gray-200 dark:border-slate-700 overflow-hidden">
        <div className="p-4 border-b border-gray-200 dark:border-slate-700 flex items-center justify-between">
          <h2 className="text-base font-semibold text-gray-900 dark:text-white">Backup Archive History</h2>
          <Button
            variant="outline"
            size="sm"
            onClick={() => queryClient.invalidateQueries({ queryKey: ['backups'] })}
            disabled={loadingBackups}
            className="flex items-center gap-1 text-xs"
          >
            <RefreshCw size={12} className={loadingBackups ? 'animate-spin' : ''} />
            Refresh
          </Button>
        </div>

        {loadingBackups ? (
          <div className="p-8 text-center text-sm text-gray-500 dark:text-gray-400 flex items-center justify-center gap-2">
            <RefreshCw className="animate-spin h-4 w-4" /> Loading backup archives...
          </div>
        ) : !backups || backups.length === 0 ? (
          <div className="p-8 text-center text-sm text-gray-500 dark:text-gray-400">
            No backup archives found. Click <strong>"Backup Now"</strong> above to generate your first backup.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 dark:divide-slate-700">
              <thead className="bg-gray-50 dark:bg-slate-800/80">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                    Archive Date
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                    Filename
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                    Type
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                    Size
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                    Integrity
                  </th>
                  <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white dark:bg-slate-800 divide-y divide-gray-200 dark:divide-slate-700">
                {backups.map((backup: BackupMetadata) => (
                  <tr key={backup.filename} className="hover:bg-gray-50 dark:hover:bg-slate-750 transition-colors">
                    <td className="px-4 py-3 text-sm text-gray-900 dark:text-gray-200 whitespace-nowrap">
                      {format(new Date(backup.created_at), 'dd MMM yyyy, HH:mm:ss')}
                    </td>
                    <td className="px-4 py-3 text-sm font-mono text-gray-600 dark:text-gray-400 whitespace-nowrap">
                      {backup.filename}
                    </td>
                    <td className="px-4 py-3 text-sm whitespace-nowrap">
                      {renderBackupTypeBadge(backup.backup_type)}
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-600 dark:text-gray-400 whitespace-nowrap">
                      {formatBytes(backup.size_bytes)}
                    </td>
                    <td className="px-4 py-3 text-sm whitespace-nowrap">
                      {backup.status === 'valid' ? (
                        <span className="inline-flex items-center gap-1 text-emerald-600 dark:text-emerald-400 font-medium text-xs">
                          <CheckCircle size={14} /> Valid
                        </span>
                      ) : (
                        <span
                          className="inline-flex items-center gap-1 text-red-600 dark:text-red-400 font-medium text-xs"
                          title={backup.validation_error}
                        >
                          <XCircle size={14} /> Corrupt
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-sm text-right space-x-2 whitespace-nowrap">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleRestoreClick(backup)}
                        disabled={backup.status !== 'valid' || restoreBackupMut.isPending}
                        className="text-xs"
                      >
                        <RotateCcw size={12} className="mr-1" />
                        Restore
                      </Button>
                      <Button
                        variant="destructive"
                        size="sm"
                        onClick={() => {
                          if (window.confirm(`Are you sure you want to permanently delete ${backup.filename}?`)) {
                            deleteBackupMut.mutate(backup.filename);
                          }
                        }}
                        disabled={deleteBackupMut.isPending}
                        className="text-xs"
                      >
                        <Trash2 size={12} className="mr-1" />
                        Delete
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Restore Confirmation Modal */}
      {restoreDialogOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 animate-in fade-in duration-150">
          <div className="bg-white dark:bg-slate-900 rounded-lg shadow-xl w-full max-w-lg overflow-hidden border border-gray-200 dark:border-slate-800">
            {/* Modal Header */}
            <div className="flex justify-between items-center p-4 border-b border-gray-200 dark:border-slate-800 bg-red-50 dark:bg-red-950/40">
              <div className="flex items-center gap-2 text-red-700 dark:text-red-400 font-semibold text-base">
                <AlertTriangle className="h-5 w-5" />
                <span>Destructive Operation: Database Restore</span>
              </div>
              <button
                onClick={() => setRestoreDialogOpen(false)}
                className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-200"
              >
                <X size={20} />
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-6 space-y-4">
              <div className="text-sm text-gray-700 dark:text-gray-300 leading-relaxed">
                Restoring this backup will{' '}
                <strong className="text-red-600 dark:text-red-400">completely replace the current database state</strong>.
                Any transactions created since this backup was taken will be overwritten.
              </div>

              <div className="bg-gray-50 dark:bg-slate-800/60 p-3 rounded-lg border border-gray-200 dark:border-slate-700 text-xs space-y-1">
                <p>
                  <strong className="text-gray-700 dark:text-gray-200">Target Backup:</strong>{' '}
                  <span className="font-mono text-gray-900 dark:text-white">{selectedBackup?.filename}</span>
                </p>
                <p>
                  <strong className="text-gray-700 dark:text-gray-200">Snapshot Time:</strong>{' '}
                  {selectedBackup ? format(new Date(selectedBackup.created_at), 'dd MMM yyyy, HH:mm:ss') : ''}
                </p>
                <p>
                  <strong className="text-gray-700 dark:text-gray-200">Safety Guarantee:</strong> An automatic
                  pre-restore backup snapshot will be captured immediately prior to file replacement.
                </p>
              </div>

              <div className="space-y-2 pt-2">
                <label className="block text-xs font-bold uppercase tracking-wider text-red-700 dark:text-red-400">
                  Type RESTORE below to proceed
                </label>
                <Input
                  value={confirmationText}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) => setConfirmationText(e.target.value)}
                  placeholder="RESTORE"
                  className="border-red-300 dark:border-red-800 focus:border-red-500 focus:ring-red-500"
                />
              </div>
            </div>

            {/* Modal Footer */}
            <div className="p-4 bg-gray-50 dark:bg-slate-800/80 border-t border-gray-200 dark:border-slate-800 flex justify-end gap-3">
              <Button
                variant="outline"
                onClick={() => setRestoreDialogOpen(false)}
                disabled={restoreBackupMut.isPending}
              >
                Cancel
              </Button>
              <Button
                variant="destructive"
                onClick={handleRestoreConfirm}
                disabled={confirmationText.trim() !== 'RESTORE' || restoreBackupMut.isPending}
                className="flex items-center gap-2"
              >
                {restoreBackupMut.isPending ? <RefreshCw className="animate-spin h-4 w-4" /> : <RotateCcw size={16} />}
                Confirm & Restore Database
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
