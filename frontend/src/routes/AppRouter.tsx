import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthLayout } from '@/layouts/AuthLayout';
import { AppLayout } from '@/layouts/AppLayout';
import { OnboardingLayout } from '@/layouts/OnboardingLayout';
import { Login } from '@/pages/Login';
import { Register } from '@/pages/Register';
import { CompanySelect } from '@/pages/CompanySelect';
import { Dashboard } from '@/pages/Dashboard';
import CustomersPage from '@/pages/CustomersPage';
import VendorsPage from '@/pages/VendorsPage';
import ProductsPage from '@/pages/ProductsPage';
import ServicesPage from '@/pages/ServicesPage';
import QuotationsPage from '@/pages/QuotationsPage';
import QuotationDetailsPage from '@/pages/QuotationDetailsPage';
import QuotationFormPage from '@/pages/QuotationFormPage';
import InvoicesPage from '@/pages/InvoicesPage';
import InvoiceFormPage from '@/pages/InvoiceFormPage';
import InvoiceDetailsPage from '@/pages/InvoiceDetailsPage';
import VendorBillListPage from '@/pages/purchases/VendorBillListPage';
import VendorBillFormPage from '@/pages/purchases/VendorBillFormPage';
import VendorBillViewPage from '@/pages/purchases/VendorBillViewPage';

// Sales Returns
import SalesReturnsPage from '@/pages/SalesReturnsPage';
import SalesReturnFormPage from '@/pages/SalesReturnFormPage';
import SalesReturnViewPage from '@/pages/SalesReturnViewPage';

// Vendor Returns
import VendorReturnListPage from '@/pages/purchases/VendorReturnListPage';
import VendorReturnFormPage from '@/pages/purchases/VendorReturnFormPage';
import VendorReturnViewPage from '@/pages/purchases/VendorReturnViewPage';

// Reports
import ReportsDashboard from '@/pages/reports/ReportsDashboard';

// Settings
import SettingsLayout from '@/layouts/SettingsLayout';
import CompanySetupPage from '@/pages/CompanySetupPage';
import UserProfilePage from '@/pages/UserProfilePage';
import AppearancePage from '@/pages/AppearancePage';
import AboutPage from '@/pages/AboutPage';
import IntegrationsPage from '@/pages/settings/IntegrationsPage';
import BackupSettingsPage from '@/pages/settings/BackupSettingsPage';

import { PrintInvoice } from '@/pages/print/PrintInvoice';
import { PrintQuotation } from '@/pages/print/PrintQuotation';

export function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/app/dashboard" replace />} />
        
        {/* Auth routes */}
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/companies" element={<CompanySelect />} />
        </Route>
        {/* Onboarding routes */}
        <Route element={<OnboardingLayout />}>
          <Route path="/onboarding/company" element={<CompanySetupPage />} />
        </Route>

        {/* Isolated print routes for backend Playwright rendering */}
        <Route path="/print/invoice/:id" element={<PrintInvoice />} />
        <Route path="/print/quotation/:id" element={<PrintQuotation />} />

        {/* App routes */}
        <Route path="/app" element={<AppLayout />}>
          <Route path="dashboard" element={<Dashboard />} />

          <Route path="settings" element={<SettingsLayout />}>
            <Route index element={<Navigate to="company" replace />} />
            <Route path="company" element={<CompanySetupPage />} />
            <Route path="integrations" element={<IntegrationsPage />} />
            <Route path="backups" element={<BackupSettingsPage />} />
            <Route path="appearance" element={<AppearancePage />} />
            <Route path="profile" element={<UserProfilePage />} />
            <Route path="about" element={<AboutPage />} />
          </Route>
          <Route path="customers" element={<CustomersPage />} />
          <Route path="vendors" element={<VendorsPage />} />
          <Route path="products" element={<ProductsPage />} />
          <Route path="services" element={<ServicesPage />} />
          <Route path="quotations" element={<QuotationsPage />} />
          <Route path="quotations/new" element={<QuotationFormPage />} />
          <Route path="quotations/:id" element={<QuotationDetailsPage />} />
          <Route path="quotations/:id/edit" element={<QuotationFormPage />} />
          <Route path="invoices" element={<InvoicesPage />} />
          <Route path="invoices/new" element={<InvoiceFormPage />} />
          <Route path="invoices/:id" element={<InvoiceDetailsPage />} />
          <Route path="invoices/:id/edit" element={<InvoiceFormPage />} />
          <Route path="vendor-bills" element={<VendorBillListPage />} />
          <Route path="vendor-bills/new" element={<VendorBillFormPage />} />
          <Route path="vendor-bills/:id" element={<VendorBillViewPage />} />
          <Route path="vendor-bills/:id/edit" element={<VendorBillFormPage />} />

          {/* Sales Returns */}
          <Route path="sales-returns" element={<SalesReturnsPage />} />
          <Route path="sales-returns/new" element={<SalesReturnFormPage />} />
          <Route path="sales-returns/:id" element={<SalesReturnViewPage />} />

          {/* Vendor Returns */}
          <Route path="purchases/vendor-returns" element={<VendorReturnListPage />} />
          <Route path="purchases/vendor-returns/new" element={<VendorReturnFormPage />} />
          <Route path="purchases/vendor-returns/:id" element={<VendorReturnViewPage />} />
          <Route path="purchases/vendor-returns/:id/edit" element={<VendorReturnFormPage />} />
          
          <Route path="reports" element={<ReportsDashboard />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
