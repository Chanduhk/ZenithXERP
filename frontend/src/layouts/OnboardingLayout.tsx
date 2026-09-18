import { Outlet, Navigate } from 'react-router-dom';
import { useAuthStore } from '@/stores/authStore';
import { useCompanyStore } from '@/stores/companyStore';

export function OnboardingLayout() {
  const { isAuthenticated } = useAuthStore();
  const { activeCompanyId } = useCompanyStore();

  if (!isAuthenticated()) {
    return <Navigate to="/login" replace />;
  }

  if (activeCompanyId) {
    return <Navigate to="/app/dashboard" replace />;
  }

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-800/50 py-12">
      <Outlet />
    </div>
  );
}
