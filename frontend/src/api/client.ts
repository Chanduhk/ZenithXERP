import axios from 'axios';
import { useAuthStore } from '@/stores/authStore';
import { useCompanyStore } from '@/stores/companyStore';

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || `http://127.0.0.1:${import.meta.env.VITE_ZENITHX_BACKEND_PORT || '8000'}/api/v1`,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use(
  (config) => {
    if (config.data instanceof FormData) {
      delete config.headers['Content-Type'];
    }

    // Add Authorization header
    const token = useAuthStore.getState().token;
    if (token) {
      config.headers['Authorization'] = `Bearer ${token}`;
    }

    // Add X-Company-ID header
    const activeCompanyId = useCompanyStore.getState().activeCompanyId;
    if (activeCompanyId) {
      config.headers['X-Company-ID'] = activeCompanyId;
    }

    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    // Handle global errors (e.g., 401 Unauthorized -> logout)
    if (error.response?.status === 401) {
      useAuthStore.getState().logout();
    }
    return Promise.reject(error);
  }
);
