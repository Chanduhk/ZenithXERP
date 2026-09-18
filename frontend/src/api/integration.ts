import { apiClient } from './client';
import type { IntegrationConnection, IntegrationCredentials } from '../types/integration';

export const IntegrationApi = {
  getIntegrations: () => 
    apiClient.get<IntegrationConnection[]>('/integrations/'),
    
  connect: (payload: IntegrationCredentials) => 
    apiClient.post<IntegrationConnection>('/integrations/', payload),
    
  testConnection: (provider: string) => 
    apiClient.post<{status: string, message: string}>(`/integrations/${provider}/test`),
    
  disconnect: (provider: string) => 
    apiClient.delete(`/integrations/${provider}`),
};
