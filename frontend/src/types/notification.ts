export interface NotificationPreference {
  event_type: string;
  channel_in_app: boolean;
  channel_email: boolean;
  channel_whatsapp: boolean;
}

export interface Notification {
  id: string;
  title: string;
  message: string;
  notification_type: string;
  severity: string;
  entity_type?: string;
  entity_id?: string;
  action_url?: string;
  is_read: boolean;
  created_at: string;
}

export interface NotificationResponse {
  items: Notification[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}
