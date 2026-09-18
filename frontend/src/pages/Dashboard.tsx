import { useQuery } from '@tanstack/react-query';
import { useAuthStore } from '@/stores/authStore';
import { useCompanyStore } from '@/stores/companyStore';
import { dashboardApi } from '@/api/dashboard';
import { DashboardCards } from '@/components/dashboard/DashboardCards';
import { DailyMetricsBarChart } from '@/components/dashboard/DailyMetricsBarChart';
import { FinancialPieChart } from '@/components/dashboard/FinancialPieChart';
import { GrowthLineChart } from '@/components/dashboard/GrowthLineChart';
import { MonthlyHistogram } from '@/components/dashboard/MonthlyHistogram';
import { FinancialBoxPlot } from '@/components/dashboard/FinancialBoxPlot';
import { TrendCandlestick } from '@/components/dashboard/TrendCandlestick';
import { Loader2, AlertCircle, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';

export function Dashboard() {
  const { user } = useAuthStore();
  const { activeCompany } = useCompanyStore();

  const { data, isLoading, isError, error, refetch, isFetching } = useQuery({
    queryKey: ['dashboard', activeCompany?.id],
    queryFn: () => dashboardApi.getMetrics(),
    enabled: !!activeCompany?.id,
    staleTime: 1000 * 60 * 5, // 5 minutes
  });


  if (!activeCompany) {
    return (
      <div className="flex flex-col items-center justify-center h-96 text-slate-500 dark:text-slate-400">
        <AlertCircle className="w-12 h-12 mb-4 text-slate-400" />
        <h3 className="text-lg font-medium text-slate-700 dark:text-slate-300">No Company Selected</h3>
        <p>Please select a company to view the dashboard.</p>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center h-96 text-slate-500 dark:text-slate-400">
        <Loader2 className="w-8 h-8 animate-spin mb-4 text-blue-500" />
        <p>Loading dashboard metrics...</p>
      </div>
    );
  }

  if (isError || !data) {
    return (
      <div className="bg-rose-50 border border-rose-200 rounded-lg p-6 flex flex-col items-center text-rose-700">
        <AlertCircle className="w-10 h-10 mb-2" />
        <h3 className="text-lg font-bold mb-1">Failed to load dashboard</h3>
        <p className="mb-4">{(error as any)?.response?.data?.detail || 'An unexpected error occurred.'}</p>
        <button 
          onClick={() => refetch()}
          className="px-4 py-2 bg-rose-600 text-white rounded shadow-sm hover:bg-rose-700 font-medium"
        >
          Try Again
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-col sm:flex-row sm:justify-between sm:items-end gap-4 print-hidden">
        <div>
          <h2 className="text-2xl font-bold text-slate-800 dark:text-slate-200 mb-1">Welcome back, {user?.username}</h2>
          <p className="text-slate-500 dark:text-slate-400">
            Overview for <span className="font-semibold text-slate-700 dark:text-slate-300">{activeCompany.name}</span>
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => refetch()} disabled={isFetching} className="flex items-center gap-2">
            <RefreshCw className={`w-4 h-4 ${isFetching ? 'animate-spin' : ''}`} /> 
            {isFetching ? 'Refreshing...' : 'Refresh'}
          </Button>
        </div>
      </div>

      <div id="dashboard-print-area" className="space-y-6 print-content">
        <DashboardCards data={data} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <DailyMetricsBarChart data={data} />
        <FinancialPieChart data={data} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <TrendCandlestick data={data} />
        <GrowthLineChart data={data} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <MonthlyHistogram data={data} />
        <FinancialBoxPlot data={data} />
      </div>
      </div>
    </div>
  );
}
