import { useMemo } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import type { DashboardMetricsResponse } from '@/types/dashboard';

interface Props {
  data: DashboardMetricsResponse;
}

export function GrowthLineChart({ data }: Props) {
  const chartData = useMemo(() => {
    const { invoices, customers, vendors, products } = data.growth_series;
    
    // Get all unique dates
    const allDates = new Set([
      ...invoices,
      ...customers,
      ...vendors,
      ...products,
    ]);
    
    const sortedDates = Array.from(allDates).sort();
    
    let invCount = 0;
    let cusCount = 0;
    let venCount = 0;
    let proCount = 0;

    return sortedDates.map(date => {
      invCount += invoices.filter(d => d === date).length;
      cusCount += customers.filter(d => d === date).length;
      venCount += vendors.filter(d => d === date).length;
      proCount += products.filter(d => d === date).length;
      
      return {
        date,
        Invoices: invCount,
        Customers: cusCount,
        Vendors: venCount,
        Products: proCount,
      };
    });
  }, [data.growth_series]);

  return (
    <div className="bg-white dark:bg-[#111827] p-6 rounded-xl shadow-sm border border-slate-100 flex flex-col h-96">
      <h3 className="text-lg font-medium text-slate-800 dark:text-slate-200 mb-4 flex-shrink-0">System Growth</h3>
      <div className="flex-1 w-full min-h-0 relative">
        {chartData.length === 0 ? (
          <div className="flex items-center justify-center h-full text-slate-400 italic">
            No history available yet.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData} margin={{ top: 10, right: 30, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
              <XAxis 
                dataKey="date" 
                tickLine={false} 
                axisLine={false}
                minTickGap={30}
              />
              <YAxis tickLine={false} axisLine={false} allowDecimals={false} />
              <Tooltip 
                contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
              />
              <Legend iconType="circle" />
              <Line type="monotone" dataKey="Invoices" stroke="#3b82f6" strokeWidth={3} dot={false} activeDot={{ r: 6 }} />
              <Line type="monotone" dataKey="Customers" stroke="#10b981" strokeWidth={3} dot={false} activeDot={{ r: 6 }} />
              <Line type="monotone" dataKey="Vendors" stroke="#f59e0b" strokeWidth={3} dot={false} activeDot={{ r: 6 }} />
              <Line type="monotone" dataKey="Products" stroke="#8b5cf6" strokeWidth={3} dot={false} activeDot={{ r: 6 }} />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
