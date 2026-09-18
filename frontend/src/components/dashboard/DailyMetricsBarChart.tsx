import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { formatCurrency } from '@/lib/utils';
import type { DashboardMetricsResponse } from '@/types/dashboard';

interface Props {
  data: DashboardMetricsResponse;
}

export function DailyMetricsBarChart({ data }: Props) {
  const chartData = [
    {
      name: 'Today',
      Sales: data.todays_sales,
      Purchase: data.todays_purchase,
      Income: data.todays_income,
    },
  ];

  return (
    <div className="bg-white dark:bg-[#111827] p-6 rounded-xl shadow-sm border border-slate-100 flex flex-col h-96">
      <h3 className="text-lg font-medium text-slate-800 dark:text-slate-200 mb-4 flex-shrink-0">Daily Activity</h3>
      <div className="flex-1 w-full min-h-0 relative">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
            <XAxis dataKey="name" tickLine={false} axisLine={false} />
            <YAxis 
              tickFormatter={(value) => `₹${(value / 1000).toFixed(0)}k`}
              tickLine={false} 
              axisLine={false} 
            />
            <Tooltip 
              formatter={(value: any) => formatCurrency(Number(value))}
              cursor={{ fill: '#f1f5f9' }}
              contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
            />
            <Legend iconType="circle" />
            <Bar dataKey="Sales" fill="#3b82f6" radius={[4, 4, 0, 0]} maxBarSize={60} />
            <Bar dataKey="Purchase" fill="#f59e0b" radius={[4, 4, 0, 0]} maxBarSize={60} />
            <Bar dataKey="Income" fill="#10b981" radius={[4, 4, 0, 0]} maxBarSize={60} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
