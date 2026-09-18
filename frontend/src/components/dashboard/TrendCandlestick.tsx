import { useState, useMemo } from 'react';
import Chart from 'react-apexcharts';
import { startOfWeek, startOfMonth, startOfYear, format, parseISO } from 'date-fns';
import { formatCurrency } from '@/lib/utils';
import type { DashboardMetricsResponse, TransactionHistoryItem } from '@/types/dashboard';

interface Props {
  data: DashboardMetricsResponse;
}

type Period = 'weekly' | 'monthly' | 'yearly';

function aggregateOHLC(history: TransactionHistoryItem[], period: Period) {
  // 1. Group by exact date to get daily totals
  const dailyTotals = new Map<string, number>();
  for (const item of history) {
    if (!item.date) continue;
    const dateStr = item.date.split(' ')[0]; // just the date part
    const current = dailyTotals.get(dateStr) || 0;
    dailyTotals.set(dateStr, current + item.value);
  }

  // 2. Group daily totals into the requested period
  const periodGroups = new Map<string, number[]>();
  
  for (const [dateStr, total] of Array.from(dailyTotals.entries())) {
    const d = parseISO(dateStr);
    let periodKey = '';
    
    if (period === 'weekly') {
      periodKey = format(startOfWeek(d, { weekStartsOn: 1 }), 'yyyy-MM-dd');
    } else if (period === 'monthly') {
      periodKey = format(startOfMonth(d), 'yyyy-MM');
    } else if (period === 'yearly') {
      periodKey = format(startOfYear(d), 'yyyy');
    }
    
    const existing = periodGroups.get(periodKey) || [];
    existing.push(total);
    periodGroups.set(periodKey, existing);
  }

  // 3. Calculate OHLC for each period
  const sortedKeys = Array.from(periodGroups.keys()).sort();
  const ohlcData = sortedKeys.map(key => {
    const values = periodGroups.get(key)!;
    
    // Sort chronologically inside the period (already assuming dailyTotals were chronological, but values order here is insertion order, which is fine since we parsed from a sorted history)
    const open = values[0];
    const close = values[values.length - 1];
    const high = Math.max(...values);
    const low = Math.min(...values);
    
    // Format X-axis label nicely
    let xLabel = key;
    if (period === 'weekly') xLabel = `Wk ${key}`;
    if (period === 'monthly') xLabel = format(parseISO(`${key}-01`), 'MMM yyyy');

    return {
      x: xLabel,
      y: [open, high, low, close]
    };
  });

  return ohlcData;
}

export function TrendCandlestick({ data }: Props) {
  const [period, setPeriod] = useState<Period>('monthly');
  const [type, setType] = useState<'sales' | 'purchase'>('sales');

  const chartData = useMemo(() => {
    const history = type === 'sales' ? data.sales_history : data.purchase_history;
    const aggregated = aggregateOHLC(history, period);
    return [{ data: aggregated }];
  }, [data, period, type]);

  const options = {
    chart: {
      type: 'candlestick' as const,
      toolbar: { show: false },
      parentHeightOffset: 0,
    },
    plotOptions: {
      candlestick: {
        colors: {
          upward: '#10b981',
          downward: '#ef4444'
        }
      }
    },
    xaxis: {
      labels: {
        style: { colors: '#64748b' }
      }
    },
    yaxis: {
      labels: {
        formatter: (value: number) => `₹${(value / 1000).toFixed(0)}k`,
        style: { colors: '#64748b' }
      }
    },
    tooltip: {
      y: {
        formatter: (value: number) => formatCurrency(value)
      }
    },
    grid: {
      borderColor: '#e2e8f0',
      strokeDashArray: 3,
      yaxis: { lines: { show: true } },
      xaxis: { lines: { show: false } }
    }
  };

  return (
    <div className="bg-white dark:bg-[#111827] p-6 rounded-xl shadow-sm border border-slate-100 flex flex-col h-96">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center mb-4 gap-4 flex-shrink-0">
        <h3 className="text-lg font-medium text-slate-800 dark:text-slate-200">Trend Analytics</h3>
        
        <div className="flex gap-2">
          <select 
            className="text-sm border-slate-200 dark:border-slate-800 rounded-md shadow-sm bg-slate-50 dark:bg-slate-800/50 focus:ring-blue-500 focus:border-blue-500 py-1"
            value={type}
            onChange={(e) => setType(e.target.value as 'sales' | 'purchase')}
          >
            <option value="sales">Sales Trend</option>
            <option value="purchase">Purchase Trend</option>
          </select>
          
          <select 
            className="text-sm border-slate-200 dark:border-slate-800 rounded-md shadow-sm bg-slate-50 dark:bg-slate-800/50 focus:ring-blue-500 focus:border-blue-500 py-1"
            value={period}
            onChange={(e) => setPeriod(e.target.value as Period)}
          >
            <option value="weekly">Weekly</option>
            <option value="monthly">Monthly</option>
            <option value="yearly">Yearly</option>
          </select>
        </div>
      </div>
      
      <div className="flex-1 w-full min-h-0 relative">
        {chartData[0].data.length === 0 ? (
           <div className="flex items-center justify-center h-full text-slate-400 italic">
             Not enough history to calculate trend.
           </div>
        ) : (
           <Chart
             options={options}
             series={chartData}
             type="candlestick"
             height="100%"
             width="100%"
           />
        )}
      </div>
    </div>
  );
}
