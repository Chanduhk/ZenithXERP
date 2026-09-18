import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { formatCurrency } from '@/lib/utils';
import type { DashboardMetricsResponse } from '@/types/dashboard';

interface Props {
  data: DashboardMetricsResponse;
}

const COLORS = ['#3b82f6', '#10b981', '#ef4444', '#f59e0b'];

export function FinancialPieChart({ data }: Props) {
  const chartData = [
    { name: 'Inventory Value', value: data.inventory_value },
    { name: 'Receivable', value: data.receivable },
    { name: 'Payable', value: data.payable },
    { name: 'Pending Payments', value: data.pending_payments },
  ].filter(item => item.value > 0);

  return (
    <div className="bg-white dark:bg-[#111827] p-6 rounded-xl shadow-sm border border-slate-100 flex flex-col md:flex-row gap-6 h-96">
      <div className="flex-1 flex flex-col min-w-0">
        <h3 className="text-lg font-medium text-slate-800 dark:text-slate-200 mb-4 flex-shrink-0">Financial Distribution</h3>
        <div className="flex-1 w-full min-h-0 relative">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={chartData}
                cx="50%"
                cy="50%"
                innerRadius={60}
                outerRadius={80}
                paddingAngle={5}
                dataKey="value"
              >
                {chartData.map((_, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip 
                formatter={(value: any) => formatCurrency(Number(value))}
                contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
              />
              <Legend verticalAlign="bottom" height={36} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>
      
      <div className="w-full md:w-1/3 flex flex-col">
        <h3 className="text-sm font-semibold text-rose-600 mb-3 flex items-center gap-2 uppercase tracking-wider">
          <span className="w-2 h-2 rounded-full bg-rose-500 animate-pulse"></span>
          Low Stock Alerts ({data.low_stock})
        </h3>
        <div className="flex-1 overflow-y-auto pr-2 space-y-3 custom-scrollbar">
          {data.low_stock_items && data.low_stock_items.length > 0 ? (
            data.low_stock_items.map((item, i) => (
              <div key={i} className="flex justify-between items-center text-sm p-2 bg-rose-50 rounded-md border border-rose-100">
                <span className="font-medium text-slate-700 dark:text-slate-300 truncate mr-2" title={item.name}>{item.name}</span>
                <span className="text-rose-600 font-bold bg-white dark:bg-[#111827] px-2 py-0.5 rounded shadow-sm">{item.stock}</span>
              </div>
            ))
          ) : (
            <div className="text-sm text-slate-500 dark:text-slate-400 italic p-4 text-center bg-slate-50 dark:bg-slate-800/50 rounded-lg">
              Stock levels are healthy.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
