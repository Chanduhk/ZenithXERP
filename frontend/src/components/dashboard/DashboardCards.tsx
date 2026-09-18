import { formatCurrency } from '@/lib/utils';
import type { DashboardMetricsResponse } from '@/types/dashboard';
import { IndianRupee, TrendingUp, CreditCard, Wallet } from 'lucide-react';

interface Props {
  data: DashboardMetricsResponse;
}

export function DashboardCards({ data }: Props) {
  const cards = [
    {
      title: 'Total Revenue',
      value: formatCurrency(data.revenue),
      icon: IndianRupee,
      color: 'bg-blue-500',
      lightColor: 'bg-blue-50',
      textColor: 'text-blue-600'
    },
    {
      title: 'Total Receivable',
      value: formatCurrency(data.receivable),
      icon: TrendingUp,
      color: 'bg-emerald-500',
      lightColor: 'bg-emerald-50',
      textColor: 'text-emerald-600'
    },
    {
      title: 'Total Payable',
      value: formatCurrency(data.payable),
      icon: CreditCard,
      color: 'bg-amber-500',
      lightColor: 'bg-amber-50',
      textColor: 'text-amber-600'
    },
    {
      title: 'Inventory Value',
      value: formatCurrency(data.inventory_value),
      icon: Wallet,
      color: 'bg-purple-500',
      lightColor: 'bg-purple-50',
      textColor: 'text-purple-600'
    }
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-6">
      {cards.map((card, i) => (
        <div key={i} className="bg-white dark:bg-[#111827] rounded-xl p-6 shadow-sm border border-slate-100 flex items-center gap-4">
          <div className={`p-4 rounded-full ${card.lightColor} ${card.textColor}`}>
            <card.icon className="w-6 h-6" />
          </div>
          <div>
            <p className="text-sm font-medium text-slate-500 dark:text-slate-400">{card.title}</p>
            <h3 className="text-2xl font-bold text-slate-800 dark:text-slate-200">{card.value}</h3>
          </div>
        </div>
      ))}
    </div>
  );
}
