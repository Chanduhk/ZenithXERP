import React, { useState, useEffect } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Save, Bell } from 'lucide-react';
import { useAuthStore } from '@/stores/authStore';
import { authApi } from '@/api/auth';
import { NotificationApi } from '@/api/notification';
import { Button } from '@/components/ui/button';

function NotificationPreferencesSection() {
  const queryClient = useQueryClient();
  const { data: preferences = [], isLoading } = useQuery({
    queryKey: ['notification_preferences'],
    queryFn: async () => {
      const res = await NotificationApi.getPreferences();
      return res.data;
    }
  });

  const updateMutation = useMutation({
    mutationFn: NotificationApi.updatePreference,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notification_preferences'] });
    }
  });

  const handleToggle = (pref: any, channel: 'channel_in_app' | 'channel_email' | 'channel_whatsapp') => {
    updateMutation.mutate({
      ...pref,
      [channel]: !pref[channel]
    });
  };

  if (isLoading) return <div className="p-4">Loading preferences...</div>;

  return (
    <div className="bg-white dark:bg-[#111827] shadow rounded-lg p-6">
      <div className="flex justify-between items-center mb-4 border-b dark:border-slate-800 pb-2">
        <h2 className="text-lg font-medium text-gray-900 dark:text-white flex items-center gap-2">
          <Bell size={20} /> Notification Preferences
        </h2>
      </div>
      
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200 dark:divide-slate-700">
          <thead>
            <tr>
              <th className="px-3 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Event</th>
              <th className="px-3 py-3 text-center text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">In-App</th>
              <th className="px-3 py-3 text-center text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Email</th>
              <th className="px-3 py-3 text-center text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">WhatsApp</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100 dark:divide-slate-800">
            {preferences.map((pref: any) => (
              <tr key={pref.event_type}>
                <td className="px-3 py-4 text-sm text-gray-900 dark:text-gray-200 capitalize">
                  {pref.event_type.replace('_', ' ')}
                </td>
                <td className="px-3 py-4 text-center">
                  <input 
                    type="checkbox" 
                    checked={pref.channel_in_app} 
                    onChange={() => handleToggle(pref, 'channel_in_app')}
                    className="rounded text-blue-600 border-gray-300 dark:border-slate-600 dark:bg-slate-700 focus:ring-blue-500"
                  />
                </td>
                <td className="px-3 py-4 text-center">
                  <input 
                    type="checkbox" 
                    checked={pref.channel_email} 
                    onChange={() => handleToggle(pref, 'channel_email')}
                    className="rounded text-blue-600 border-gray-300 dark:border-slate-600 dark:bg-slate-700 focus:ring-blue-500"
                  />
                </td>
                <td className="px-3 py-4 text-center">
                  <input 
                    type="checkbox" 
                    checked={pref.channel_whatsapp} 
                    onChange={() => handleToggle(pref, 'channel_whatsapp')}
                    className="rounded text-blue-600 border-gray-300 dark:border-slate-600 dark:bg-slate-700 focus:ring-blue-500"
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default function UserProfilePage() {
  const { user, updateUser } = useAuthStore();
  
  const [profileData, setProfileData] = useState({
    username: '',
    email: '',
    full_name: ''
  });
  
  const [passwordData, setPasswordData] = useState({
    old_password: '',
    new_password: '',
    confirm_password: ''
  });
  
  const [isProfileDirty, setIsProfileDirty] = useState(false);
  const [passwordError, setPasswordError] = useState('');

  useEffect(() => {
    if (user) {
      setProfileData({
        username: user.username,
        email: user.email || '',
        full_name: user.full_name || ''
      });
      setIsProfileDirty(false);
    }
  }, [user]);

  const profileMutation = useMutation({
    mutationFn: (data: typeof profileData) => authApi.updateProfile({
      email: data.email || null,
      full_name: data.full_name || null
    }),
    onSuccess: (updatedUser) => {
      updateUser(updatedUser);
      setIsProfileDirty(false);
      alert('Profile updated successfully.');
    },
    onError: (error: any) => {
      alert(`Failed to update profile: ${error.message}`);
    }
  });

  const passwordMutation = useMutation({
    mutationFn: (data: typeof passwordData) => authApi.changePassword({
      old_password: data.old_password,
      new_password: data.new_password
    }),
    onSuccess: () => {
      setPasswordData({ old_password: '', new_password: '', confirm_password: '' });
      setPasswordError('');
      alert('Password changed successfully.');
    },
    onError: (error: any) => {
      const detail = error.response?.data?.detail;
      setPasswordError(typeof detail === 'string' ? detail : 'Failed to change password.');
    }
  });

  const handleProfileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setProfileData(prev => ({ ...prev, [name]: value }));
    setIsProfileDirty(true);
  };

  const handlePasswordChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setPasswordData(prev => ({ ...prev, [name]: value }));
    setPasswordError('');
  };

  const handleProfileSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    profileMutation.mutate(profileData);
  };

  const handlePasswordSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (passwordData.new_password !== passwordData.confirm_password) {
      setPasswordError('New passwords do not match');
      return;
    }
    if (passwordData.new_password.length < 6) {
      setPasswordError('Password must be at least 6 characters');
      return;
    }
    passwordMutation.mutate(passwordData);
  };

  return (
    <div className="max-w-4xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">User Profile</h1>
        <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500 mt-1">Manage your account settings and password.</p>
      </div>

      <div className="space-y-8">
        
        {/* Profile Information */}
        <form onSubmit={handleProfileSubmit} className="bg-white dark:bg-[#111827] dark:bg-[#111827] shadow rounded-lg p-6">
          <div className="flex justify-between items-center mb-4 border-b dark:border-slate-800 pb-2">
            <h2 className="text-lg font-medium text-gray-900 dark:text-white">Profile Information</h2>
            <Button 
              type="submit"
              disabled={!isProfileDirty || profileMutation.isPending}
              className="flex items-center space-x-2"
            >
              <Save className="h-4 w-4" />
              <span>{profileMutation.isPending ? 'Saving...' : 'Save Profile'}</span>
            </Button>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">Username</label>
              <input 
                type="text" 
                value={profileData.username} 
                disabled
                className="mt-1 block w-full rounded-md border-gray-300 dark:border-slate-700 bg-gray-50 dark:bg-slate-800 text-gray-500 dark:text-gray-400 dark:text-gray-500 shadow-sm sm:text-sm p-2 border" 
              />
              <p className="mt-1 text-xs text-gray-500 dark:text-gray-400 dark:text-gray-500">Username cannot be changed.</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">Full Name</label>
              <input 
                type="text" 
                name="full_name"
                value={profileData.full_name} 
                onChange={handleProfileChange}
                className="mt-1 block w-full rounded-md border-gray-300 dark:border-slate-700 dark:bg-slate-800 dark:text-white shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm p-2 border" 
              />
            </div>
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">Email Address</label>
              <input 
                type="email" 
                name="email"
                value={profileData.email} 
                onChange={handleProfileChange}
                className="mt-1 block w-full rounded-md border-gray-300 dark:border-slate-700 dark:bg-slate-800 dark:text-white shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm p-2 border" 
              />
            </div>
          </div>
        </form>

        {/* Change Password */}
        <form onSubmit={handlePasswordSubmit} className="bg-white dark:bg-[#111827] dark:bg-[#111827] shadow rounded-lg p-6">
          <div className="flex justify-between items-center mb-4 border-b dark:border-slate-800 pb-2">
            <h2 className="text-lg font-medium text-gray-900 dark:text-white">Change Password</h2>
            <Button 
              type="submit"
              disabled={!passwordData.old_password || !passwordData.new_password || passwordMutation.isPending}
              className="flex items-center space-x-2"
            >
              <Save className="h-4 w-4" />
              <span>{passwordMutation.isPending ? 'Updating...' : 'Update Password'}</span>
            </Button>
          </div>
          
          <div className="space-y-4 max-w-md">
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">Current Password</label>
              <input 
                type="password" 
                name="old_password"
                required
                value={passwordData.old_password} 
                onChange={handlePasswordChange}
                className="mt-1 block w-full rounded-md border-gray-300 dark:border-slate-700 dark:bg-slate-800 dark:text-white shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm p-2 border" 
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">New Password</label>
              <input 
                type="password" 
                name="new_password"
                required
                value={passwordData.new_password} 
                onChange={handlePasswordChange}
                className="mt-1 block w-full rounded-md border-gray-300 dark:border-slate-700 dark:bg-slate-800 dark:text-white shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm p-2 border" 
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">Confirm New Password</label>
              <input 
                type="password" 
                name="confirm_password"
                required
                value={passwordData.confirm_password} 
                onChange={handlePasswordChange}
                className="mt-1 block w-full rounded-md border-gray-300 dark:border-slate-700 dark:bg-slate-800 dark:text-white shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm p-2 border" 
              />
            </div>
            
            {passwordError && (
              <div className="text-red-500 text-sm mt-2">
                {passwordError}
              </div>
            )}
          </div>
        </form>

        {/* Notification Preferences */}
        <NotificationPreferencesSection />

      </div>
    </div>
  );
}
