export interface TrendItem {
  month: string;
  value: number;
}

export interface TopItem {
  name: string;
  value: number;
}

export interface LowStockItem {
  name: string;
  stock: number;
}

export interface DailyDistributions {
  revenue: number[];
  profit: number[];
  pending: number[];
}

export interface TransactionHistoryItem {
  date: string;
  value: number;
}

export interface GrowthSeries {
  invoices: string[];
  customers: string[];
  vendors: string[];
  products: string[];
}

export interface DashboardMetricsResponse {
  todays_sales: number;
  todays_purchase: number;
  todays_expense: number;
  todays_income: number;
  cash_balance: number;
  bank_balance: number;
  receivable: number;
  payable: number;
  inventory_value: number;
  low_stock: number;
  total_customers: number;
  total_vendors: number;
  total_products: number;
  active_projects: number;
  total_invoices: number;
  revenue: number;
  pending_payments: number;
  recent_activity: number;
  
  sales_trend: TrendItem[];
  purchase_trend: TrendItem[];
  revenue_trend: TrendItem[];
  profit_trend: TrendItem[];
  cash_flow: TrendItem[];
  
  top_customers: TopItem[];
  top_products: TopItem[];
  
  monthly_analytics: TrendItem[];
  
  low_stock_items: LowStockItem[];
  
  daily_distributions: DailyDistributions;
  
  sales_history: TransactionHistoryItem[];
  purchase_history: TransactionHistoryItem[];
  
  growth_series: GrowthSeries;
}
