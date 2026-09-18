export interface IntegrationConnection {
  id: string;
  provider: string;
  is_active: boolean;
  status: string;
  last_sync_at?: string;
  config: Record<string, any>;
  created_at: string;
}

export interface IntegrationCredentials {
  provider: string;
  config: Record<string, any>;
}
