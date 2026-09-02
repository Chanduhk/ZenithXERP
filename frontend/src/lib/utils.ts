import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"
import { useCompanyStore } from "@/stores/companyStore"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}


export function formatCurrency(amount: number | string | null | undefined) {
  const company = useCompanyStore.getState().activeCompany;
  const currency = company?.currency || 'INR';
  
  const num = typeof amount === 'string' ? parseFloat(amount) : (amount || 0);
  if (isNaN(num)) return new Intl.NumberFormat('en-IN', { style: 'currency', currency }).format(0);
  
  try {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: currency,
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(num);
  } catch (e) {
    // Fallback if currency code is invalid
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(num);
  }
}
