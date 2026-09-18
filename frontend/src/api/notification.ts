import { apiClient } from './client';
import type { NotificationPreference, NotificationResponse } from '../types/notification';

export const NotificationApi = {
  getNotifications: (params?: { page?: number, is_read?: boolean }) => 
    apiClient.get<NotificationResponse>('/notifications/', { params }),
    
  getUnreadCount: () => 
    apiClient.get<{unread_count: number}>('/notifications/unread-count'),
    
  markRead: (notificationId: string) => 
    apiClient.put(`/notifications/${notificationId}/read`),
    
  markAllRead: () => 
    apiClient.put<{marked_count: number}>('/notifications/read-all'),
    
  getPreferences: () => 
    apiClient.get<NotificationPreference[]>('/notifications/preferences'),
    
  updatePreference: (payload: NotificationPreference) => 
    apiClient.put('/notifications/preferences', payload),
};
