import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { Company } from '@/types/company';

interface CompanyState {
  activeCompanyId: string | null;
  activeCompany: Company | null;
  setActiveCompany: (company: Company) => void;
  clearCompany: () => void;
}

export const useCompanyStore = create<CompanyState>()(
  persist(
    (set) => ({
      activeCompanyId: null,
      activeCompany: null,
      setActiveCompany: (company) => set({ activeCompanyId: company.id, activeCompany: company }),
      clearCompany: () => set({ activeCompanyId: null, activeCompany: null }),
    }),
    {
      name: 'company-storage',
    }
  )
);
