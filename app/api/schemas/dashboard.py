from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class DashboardMetricsResponse(BaseModel):
    todays_sales: float
    todays_purchase: float
    todays_expense: float
    todays_income: float
    cash_balance: float
    bank_balance: float
    receivable: float
    payable: float
    inventory_value: float
    low_stock: int
    total_customers: int
    total_vendors: int
    total_products: int
    active_projects: int
    total_invoices: int
    revenue: float
    pending_payments: float
    recent_activity: int
    sales_trend: List[Dict[str, Any]]
    purchase_trend: List[Dict[str, Any]]
    revenue_trend: List[Dict[str, Any]]
    profit_trend: List[Dict[str, Any]]
    cash_flow: List[Dict[str, Any]]
    top_customers: List[Dict[str, Any]]
    top_products: List[Dict[str, Any]]
    monthly_analytics: List[Dict[str, Any]]
    low_stock_items: List[Dict[str, Any]]
    daily_distributions: Dict[str, Any]
    sales_history: List[Dict[str, Any]]
    purchase_history: List[Dict[str, Any]]
    growth_series: Dict[str, Any]
