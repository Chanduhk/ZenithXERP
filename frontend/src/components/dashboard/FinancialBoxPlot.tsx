import { useMemo } from 'react';
import Chart from 'react-apexcharts';
import { formatCurrency } from '@/lib/utils';
import type { DashboardMetricsResponse } from '@/types/dashboard';

interface Props {
  data: DashboardMetricsResponse;
}

function calculateQuartiles(arr: number[]) {
  if (!arr || arr.length === 0) return [0, 0, 0, 0, 0];
  
  const sorted = [...arr].sort((a, b) => a - b);
  const min = sorted[0];
  const max = sorted[sorted.length - 1];
  
  const q1 = sorted[Math.floor(sorted.length * 0.25)];
  const median = sorted[Math.floor(sorted.length * 0.5)];
  const q3 = sorted[Math.floor(sorted.length * 0.75)];
  
  return [min, q1, median, q3, max];
}

export function FinancialBoxPlot({ data }: Props) {
  const chartData = useMemo(() => {
    const { revenue, profit, pending } = data.daily_distributions;
    
    return [
      {
        type: 'boxPlot',
        data: [
          {
            x: 'Revenue',
            y: calculateQuartiles(revenue)
          },
          {
            x: 'Profit',
            y: calculateQuartiles(profit)
          },
          {
            x: 'Pending',
            y: calculateQuartiles(pending)
          }
        ]
      }
    ];
  }, [data.daily_distributions]);

  const options = {
    chart: {
      type: 'boxPlot' as const,
      toolbar: { show: false },
      parentHeightOffset: 0,
    },
    colors: ['#3b82f6'],
    plotOptions: {
      boxPlot: {
        colors: {
          upper: '#60a5fa',
          lower: '#93c5fd'
        }
      }
    },
    xaxis: {
      labels: {
        style: {
          fontSize: '13px',
          fontWeight: 500,
          colors: '#64748b'
        }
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
      <h3 className="text-lg font-medium text-slate-800 dark:text-slate-200 mb-4 flex-shrink-0">Daily Financial Distribution</h3>
      <div className="flex-1 w-full min-h-0 relative">
        {data.daily_distributions.revenue.length === 0 ? (
           <div className="flex items-center justify-center h-full text-slate-400 italic">
             No distribution data available yet.
           </div>
        ) : (
           <Chart
             options={options}
             series={chartData}
             type="boxPlot"
             height="100%"
             width="100%"
           />
        )}
      </div>
    </div>
  );
}
