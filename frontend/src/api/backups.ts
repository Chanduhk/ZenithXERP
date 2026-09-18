import { apiClient } from './client';
import type { AxiosResponse } from 'axios';

export interface BackupMetadata {
  filename: string;
  backup_type: 'manual' | 'automatic' | 'pre_restore' | 'migration';
  size_bytes: number;
  created_at: string;
  application_version: string;
  checksum: string;
  status: 'valid' | 'invalid';
  validation_error?: string;
}

export interface BackupSettings {
  automatic_backup_enabled: boolean;
  frequency: 'daily' | 'weekly';
  retention_count: number;
  backup_location: string;
}

export interface BackupSettingsUpdate {
  automatic_backup_enabled?: boolean;
  frequency?: 'daily' | 'weekly';
  retention_count?: number;
}

export const backupsApi = {
  getBackups: (): Promise<BackupMetadata[]> => 
    apiClient.get<BackupMetadata[]>('/backups').then((res: AxiosResponse<BackupMetadata[]>) => res.data),
  
  createBackup: (): Promise<BackupMetadata> => 
    apiClient.post<BackupMetadata>('/backups').then((res: AxiosResponse<BackupMetadata>) => res.data),
  
  deleteBackup: (filename: string): Promise<void> => 
    apiClient.delete(`/backups/${filename}`).then((res: AxiosResponse<void>) => res.data),
  
  restoreBackup: (filename: string): Promise<{ message: string }> => 
    apiClient.post<{ message: string }>(`/backups/${filename}/restore`, { confirmation_text: "RESTORE" }).then((res: AxiosResponse<{ message: string }>) => res.data),
    
  getSettings: (): Promise<BackupSettings> => 
    apiClient.get<BackupSettings>('/backups/settings').then((res: AxiosResponse<BackupSettings>) => res.data),
  
  updateSettings: (data: BackupSettingsUpdate): Promise<BackupSettings> => 
    apiClient.put<BackupSettings>('/backups/settings', data).then((res: AxiosResponse<BackupSettings>) => res.data),
};
