import React, { useState } from 'react';
import { Mail, MessageCircle, CheckCircle2, RefreshCw } from 'lucide-react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { IntegrationApi } from '@/api/integration';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

const PROVIDERS = [
  { id: 'smtp', name: 'Custom SMTP', icon: Mail, description: 'Connect your own email server to send invoices and notifications.' },
  { id: 'gmail', name: 'Gmail', icon: Mail, description: 'Send emails securely through your Gmail or Google Workspace account.' },
  { id: 'outlook', name: 'Microsoft Outlook', icon: Mail, description: 'Connect Microsoft Outlook / Office 365.' },
  { id: 'whatsapp', name: 'WhatsApp Business', icon: MessageCircle, description: 'Send invoices and alerts directly to WhatsApp numbers.' },
];

export default function IntegrationsPage() {
  const queryClient = useQueryClient();
  const [activeProvider, setActiveProvider] = useState<string | null>(null);
  
  const { data: connections = [] } = useQuery({
    queryKey: ['integrations'],
    queryFn: async () => {
      const res = await IntegrationApi.getIntegrations();
      return res.data;
    }
  });

  const connectMutation = useMutation({
    mutationFn: IntegrationApi.connect,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['integrations'] });
      setActiveProvider(null);
    }
  });

  const disconnectMutation = useMutation({
    mutationFn: IntegrationApi.disconnect,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['integrations'] });
    }
  });

  const testMutation = useMutation({
    mutationFn: IntegrationApi.testConnection
  });

  const handleConnect = (providerId: string, e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const formData = new FormData(e.currentTarget);
    const config: Record<string, string> = {};
    formData.forEach((value, key) => {
      if (typeof value === 'string' && value.trim() !== '') {
        config[key] = value.trim();
      }
    });
    
    connectMutation.mutate({
      provider: providerId,
      config
    });
  };

  const renderProviderForm = (providerId: string) => {
    switch (providerId) {
      case 'smtp':
        return (
          <>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-gray-300">Host</label>
                <Input name="host" placeholder="smtp.example.com" required />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-gray-300">Port</label>
                <Input name="port" type="number" placeholder="587" required />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-gray-300">Username</label>
                <Input name="username" placeholder="user@example.com" required />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-gray-300">Password / App Password</label>
                <Input name="password" type="password" required />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-gray-300">Use TLS</label>
                <select name="use_tls" className="w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm dark:bg-slate-900 dark:border-slate-700 dark:text-white">
                  <option value="true">Yes</option>
                  <option value="false">No</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-gray-300">From Email Address</label>
                <Input name="from_email" placeholder="billing@example.com" required />
              </div>
            </div>
          </>
        );
      case 'gmail':
        return (
          <>
            <p className="text-sm text-gray-500 mb-4 dark:text-gray-400">
              For Gmail, please generate an <strong>App Password</strong>. Two-factor authentication must be enabled.
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-gray-300">Gmail Address</label>
                <Input name="username" placeholder="your_email@gmail.com" required />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-gray-300">App Password</label>
                <Input name="password" type="password" required placeholder="16-character app password" />
              </div>
            </div>
          </>
        );
      case 'outlook':
        return (
          <>
            <p className="text-sm text-gray-500 mb-4 dark:text-gray-400">
              For Outlook, please use your standard login credentials, or an App Password if 2FA is active.
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-gray-300">Outlook Email</label>
                <Input name="username" placeholder="your_email@outlook.com" required />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-gray-300">Password</label>
                <Input name="password" type="password" required />
              </div>
            </div>
          </>
        );
      case 'whatsapp':
        return (
          <>
            <p className="text-sm text-gray-500 mb-4 dark:text-gray-400">
              Requires a WhatsApp Business Cloud API account.
            </p>
            <div className="grid grid-cols-1 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-gray-300">Phone Number ID</label>
                <Input name="phone_number_id" placeholder="e.g. 1023948239" required />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-gray-300">WhatsApp Business Account ID</label>
                <Input name="waba_id" placeholder="e.g. 1023948239" required />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-gray-300">Permanent Access Token</label>
                <Input name="access_token" type="password" required />
              </div>
            </div>
          </>
        );
      default:
        return null;
    }
  };

  return (
    <div className="max-w-4xl">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">App Integrations</h1>
        <p className="text-sm text-gray-500 mt-1 dark:text-gray-400">
          Connect external services to enable email delivery, WhatsApp notifications, and more.
        </p>
      </div>

      <div className="space-y-4">
        {PROVIDERS.map((provider) => {
          const connection = connections.find((c: any) => c.provider === provider.id);
          const isConnected = !!connection && connection.is_active;
          const Icon = provider.icon;
          const isExpanding = activeProvider === provider.id;

          return (
            <div key={provider.id} className="bg-white dark:bg-slate-800 rounded-lg shadow-sm border border-gray-200 dark:border-slate-700 overflow-hidden">
              <div className="p-4 flex items-center justify-between">
                <div className="flex items-center gap-4">
                  <div className={`p-2 rounded-lg ${isConnected ? 'bg-green-100 text-green-600 dark:bg-green-900/30 dark:text-green-400' : 'bg-gray-100 text-gray-600 dark:bg-slate-700 dark:text-gray-400'}`}>
                    <Icon size={24} />
                  </div>
                  <div>
                    <h3 className="font-semibold text-gray-900 dark:text-white flex items-center gap-2">
                      {provider.name}
                      {isConnected && <CheckCircle2 size={16} className="text-green-500" />}
                    </h3>
                    <p className="text-sm text-gray-500 dark:text-gray-400">{provider.description}</p>
                  </div>
                </div>
                
                <div className="flex items-center gap-2">
                  {isConnected ? (
                    <>
                      <Button 
                        variant="outline" 
                        size="sm"
                        onClick={() => testMutation.mutate(provider.id)}
                        disabled={testMutation.isPending}
                      >
                        {testMutation.isPending ? <RefreshCw className="animate-spin mr-2" size={14} /> : null}
                        Test
                      </Button>
                      <Button 
                        variant="destructive" 
                        size="sm"
                        onClick={() => disconnectMutation.mutate(provider.id)}
                        disabled={disconnectMutation.isPending}
                      >
                        Disconnect
                      </Button>
                    </>
                  ) : (
                    <Button 
                      variant="outline" 
                      onClick={() => setActiveProvider(isExpanding ? null : provider.id)}
                    >
                      {isExpanding ? 'Cancel' : 'Connect'}
                    </Button>
                  )}
                </div>
              </div>

              {/* Expansion Panel for Connecting */}
              {isExpanding && !isConnected && (
                <div className="px-4 pb-4 pt-2 border-t border-gray-100 dark:border-slate-700 bg-gray-50 dark:bg-slate-800/50">
                  <form onSubmit={(e) => handleConnect(provider.id, e)}>
                    {renderProviderForm(provider.id)}
                    <div className="mt-4 flex justify-end">
                      <Button type="submit" disabled={connectMutation.isPending}>
                        {connectMutation.isPending ? 'Connecting...' : 'Save & Connect'}
                      </Button>
                    </div>
                  </form>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
