import React, { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { authApi } from '@/api/auth';
import { useAuthStore } from '@/stores/authStore';
import { Link } from 'react-router-dom';

export function Register() {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  
  const { setAuth } = useAuthStore();
  const registerMutation = useMutation({
    mutationFn: async () => {
      // 1. Register the user
      await authApi.register({
        username,
        password,
        email: email || undefined,
        full_name: fullName || undefined,
      });
      // 2. Automatically log them in
      return authApi.login(username, password);
    },
    onSuccess: async (data) => {
      useAuthStore.setState({ token: data.access_token });
      try {
        const user = await authApi.getMe();
        setAuth(data.access_token, user);
        // AuthLayout will automatically redirect them to /companies
      } catch (err) {
        useAuthStore.setState({ token: null });
        throw err;
      }
    },
    onError: (error: any) => {
      const detail = error.response?.data?.detail;
      if (typeof detail === 'string') {
        setErrorMsg(detail);
      } else if (Array.isArray(detail)) {
        setErrorMsg(detail.map((err: any) => err.msg).join(', '));
      } else {
        setErrorMsg('Registration failed. Please try again.');
      }
    }
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg('');
    registerMutation.mutate();
  };

  return (
    <div>
      <div className="mb-6 text-center">
        <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Create an Account</h2>
        <p className="text-slate-500 dark:text-slate-400 mt-2 text-sm">Join ZenithX ERP to manage your business.</p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">Username *</label>
          <div className="mt-1">
            <input 
              type="text" 
              required 
              value={username} 
              onChange={e => setUsername(e.target.value)}
              className="appearance-none block w-full px-3 py-2 border border-slate-300 rounded-md shadow-sm placeholder-slate-400 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              placeholder="johndoe"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">Full Name</label>
          <div className="mt-1">
            <input 
              type="text" 
              value={fullName} 
              onChange={e => setFullName(e.target.value)}
              className="appearance-none block w-full px-3 py-2 border border-slate-300 rounded-md shadow-sm placeholder-slate-400 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              placeholder="John Doe"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">Email Address</label>
          <div className="mt-1">
            <input 
              type="email" 
              value={email} 
              onChange={e => setEmail(e.target.value)}
              className="appearance-none block w-full px-3 py-2 border border-slate-300 rounded-md shadow-sm placeholder-slate-400 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              placeholder="john@example.com"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">Password *</label>
          <div className="mt-1">
            <input 
              type="password" 
              required 
              value={password} 
              onChange={e => setPassword(e.target.value)}
              className="appearance-none block w-full px-3 py-2 border border-slate-300 rounded-md shadow-sm placeholder-slate-400 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              placeholder="••••••••"
            />
          </div>
        </div>
        
        {errorMsg && (
          <div className="text-red-500 text-sm p-3 bg-red-50 rounded-md border border-red-200">
            {errorMsg}
          </div>
        )}

        <div className="pt-2">
          <button 
            type="submit" 
            disabled={registerMutation.isPending}
            className="w-full flex justify-center py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 transition-colors"
          >
            {registerMutation.isPending ? 'Creating Account...' : 'Sign Up'}
          </button>
        </div>
      </form>

      <div className="mt-6 text-center text-sm text-slate-600 dark:text-slate-400">
        Already have an account?{' '}
        <Link to="/login" className="font-medium text-blue-600 hover:text-blue-500">
          Sign In
        </Link>
      </div>
    </div>
  );
}
