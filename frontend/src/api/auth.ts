import { apiClient } from './client';
import type { ApiUser, Token } from '@/types/auth';

export const authApi = {
  login: async (username: string, password: string):Promise<Token> => {
    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);
    
    const response = await apiClient.post<Token>('/auth/token', formData, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
    });
    return response.data;
  },
  
  getMe: async ():Promise<ApiUser> => {
    const response = await apiClient.get<ApiUser>('/auth/me');
    return response.data;
  },

  register: async (data: any):Promise<ApiUser> => {
    const response = await apiClient.post<ApiUser>('/auth/register', data);
    return response.data;
  },

  updateProfile: async (data: any):Promise<ApiUser> => {
    const response = await apiClient.put<ApiUser>('/auth/profile', data);
    return response.data;
  },

  changePassword: async (data: any):Promise<any> => {
    const response = await apiClient.put<any>('/auth/password', data);
    return response.data;
  }
};
