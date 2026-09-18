import { apiClient } from './client';
import type { CommunicationLog, ShareDocumentPayload } from '../types/communication';

export const CommunicationApi = {
  shareDocument: (payload: ShareDocumentPayload) => 
    apiClient.post<{status: string, log_id: string}>('/communications/share', payload),
    
  getLogs: (entityType: string, entityId: string) => 
    apiClient.get<CommunicationLog[]>(`/communications/${entityType}/${entityId}`),
};
