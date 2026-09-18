import { Outlet, Navigate, Link, useLocation } from 'react-router-dom';
import { useAuthStore } from '@/stores/authStore';
import { useCompanyStore } from '@/stores/companyStore';
import { LogOut, Building, LayoutDashboard, Users, Truck, Package, Briefcase, FileText, Receipt, ShoppingCart, Settings } from 'lucide-react';
import { FinancialCalculator } from '@/components/ui/FinancialCalculator';
import { NotificationBell } from '@/components/ui/NotificationBell';

export function AppLayout() {
  const location = useLocation();
  const { isAuthenticated, logout, user } = useAuthStore();
  const { activeCompanyId, activeCompany, clearCompany } = useCompanyStore();

  if (!isAuthenticated()) {
    return <Navigate to="/login" replace />;
  }

  if (!activeCompanyId) {
    return <Navigate to="/companies" replace />;
  }

  const handleLogout = () => {
    logout();
    clearCompany();
  };

  const handleChangeCompany = () => {
    clearCompany();
  };

  return (
    <div className="h-screen w-full flex overflow-hidden bg-slate-50 dark:bg-slate-800/50 dark:bg-[#0F172A] transition-colors">
      {/* Sidebar */}
      <aside className="w-64 h-full bg-slate-900 text-white flex flex-col flex-shrink-0">
        <div className="p-4 text-xl font-bold border-b border-slate-700">
          ZenithX ERP
        </div>
        
        <nav className="flex-1 p-4 space-y-2 overflow-y-auto">
          <Link 
            to="/app/dashboard" 
            className={`flex items-center space-x-2 p-2 rounded ${location.pathname === '/app/dashboard' ? 'bg-blue-600 text-white' : 'hover:bg-slate-800 text-slate-300 hover:text-white'}`}
          >
            <LayoutDashboard size={20} />
            <span>Dashboard</span>
          </Link>
          {/* Master Data */}
          <Link 
            to="/app/customers" 
            className={`flex items-center space-x-2 p-2 rounded ${location.pathname.startsWith('/app/customers') ? 'bg-blue-600 text-white' : 'hover:bg-slate-800 text-slate-300 hover:text-white'}`}
          >
            <Users size={20} />
            <span>Customers</span>
          </Link>
          <Link 
            to="/app/vendors" 
            className={`flex items-center space-x-2 p-2 rounded ${location.pathname.startsWith('/app/vendors') ? 'bg-blue-600 text-white' : 'hover:bg-slate-800 text-slate-300 hover:text-white'}`}
          >
            <Truck size={20} />
            <span>Vendors</span>
          </Link>
          <Link 
            to="/app/products" 
            className={`flex items-center space-x-2 p-2 rounded ${location.pathname.startsWith('/app/products') ? 'bg-blue-600 text-white' : 'hover:bg-slate-800 text-slate-300 hover:text-white'}`}
          >
            <Package size={20} />
            <span>Products</span>
          </Link>
          <Link 
            to="/app/services" 
            className={`flex items-center space-x-2 p-2 rounded ${location.pathname.startsWith('/app/services') ? 'bg-blue-600 text-white' : 'hover:bg-slate-800 text-slate-300 hover:text-white'}`}
          >
            <Briefcase size={20} />
            <span>Services</span>
          </Link>
          {/* Sales */}
          <Link 
            to="/app/quotations" 
            className={`flex items-center space-x-2 p-2 rounded ${location.pathname.startsWith('/app/quotations') ? 'bg-blue-600 text-white' : 'hover:bg-slate-800 text-slate-300 hover:text-white'}`}
          >
            <FileText size={20} />
            <span>Quotations</span>
          </Link>
          <Link 
            to="/app/invoices" 
            className={`flex items-center space-x-2 p-2 rounded ${location.pathname.startsWith('/app/invoices') ? 'bg-blue-600 text-white' : 'hover:bg-slate-800 text-slate-300 hover:text-white'}`}
          >
            <Receipt size={20} />
            <span>Invoices</span>
          </Link>
          <Link 
            to="/app/sales-returns" 
            className={`flex items-center space-x-2 p-2 rounded ml-4 ${location.pathname.startsWith('/app/sales-returns') ? 'bg-blue-600 text-white' : 'hover:bg-slate-800 text-slate-300 hover:text-white'}`}
          >
            <Receipt size={16} />
            <span className="text-sm">Sales Returns</span>
          </Link>
          {/* Purchases */}
          <Link 
            to="/app/vendor-bills" 
            className={`flex items-center space-x-2 p-2 rounded ${location.pathname.startsWith('/app/vendor-bills') ? 'bg-blue-600 text-white' : 'hover:bg-slate-800 text-slate-300 hover:text-white'}`}
          >
            <ShoppingCart size={20} />
            <span>Vendor Bills</span>
          </Link>
          <Link 
            to="/app/purchases/vendor-returns" 
            className={`flex items-center space-x-2 p-2 rounded ml-4 ${location.pathname.startsWith('/app/purchases/vendor-returns') ? 'bg-blue-600 text-white' : 'hover:bg-slate-800 text-slate-300 hover:text-white'}`}
          >
            <ShoppingCart size={16} />
            <span className="text-sm">Vendor Returns</span>
          </Link>

          <div className="pt-2 mt-2 border-t border-slate-700"></div>

          {/* Reports */}
          <Link 
            to="/app/reports" 
            className={`flex items-center space-x-2 p-2 rounded ${location.pathname.startsWith('/app/reports') ? 'bg-blue-600 text-white' : 'hover:bg-slate-800 text-slate-300 hover:text-white'}`}
          >
            <LayoutDashboard size={20} />
            <span>Reports</span>
          </Link>

          <div className="pt-2 mt-2 border-t border-slate-700"></div>

          {/* Settings */}
          <Link 
            to="/app/settings/company" 
            className={`flex items-center space-x-2 p-2 rounded ${location.pathname.startsWith('/app/settings') ? 'bg-blue-600 text-white' : 'hover:bg-slate-800 text-slate-300 hover:text-white'}`}
          >
            <Settings size={20} />
            <span>Settings</span>
          </Link>
        </nav>
        
        <div className="p-4 border-t border-slate-700">
          <div className="mb-4">
            <div className="text-xs text-slate-400 uppercase tracking-wider">Active Company</div>
            <div className="font-medium truncate">{activeCompany?.name}</div>
            <button onClick={handleChangeCompany} className="text-xs text-blue-400 hover:text-blue-300 mt-1 flex items-center">
              <Building size={14} className="mr-1"/> Change Company
            </button>
          </div>
          
          <div className="flex items-center justify-between">
            <Link to="/app/settings/profile" className="truncate pr-2 text-sm flex-1 hover:text-blue-300 transition-colors">
              {user?.username}
            </Link>
            <div className="flex items-center space-x-2">
              <button onClick={handleLogout} className="text-slate-400 hover:text-white" title="Logout">
                <LogOut size={18} />
              </button>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 h-full flex flex-col min-w-0 relative">
        <header className="bg-white dark:bg-[#111827] dark:bg-[#0B1220] shadow-sm dark:border-b dark:border-slate-800 h-16 flex-shrink-0 flex items-center justify-between px-6 transition-colors">
          <h1 className="text-xl font-semibold text-slate-800 dark:text-slate-200 dark:text-slate-100 capitalize">
            {location.pathname.split('/')[2] || 'Dashboard'}
          </h1>
          <div className="flex items-center space-x-4">
            <NotificationBell />
          </div>
        </header>
        
        <div className="flex-1 overflow-y-auto p-6 relative">
          <Outlet />
        </div>

        {/* Global Financial Calculator */}
        <FinancialCalculator />
      </main>
    </div>
  );
}
