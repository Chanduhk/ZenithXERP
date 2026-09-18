import React, { useState, useEffect } from 'react';
import type { Customer, CustomerCreate, CustomerUpdate } from '../../types/masterData';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

interface CustomerFormProps {
  initialData?: Customer;
  onSubmit: (data: CustomerCreate | CustomerUpdate) => Promise<void>;
  onCancel: () => void;
  isLoading?: boolean;
}

export function CustomerForm({ initialData, onSubmit, onCancel, isLoading }: CustomerFormProps) {
  const [formData, setFormData] = useState<Partial<Customer>>({
    name: '',
    display_name: '',
    customer_code: '',
    contact_person: '',
    alternate_mobile: '',
    customer_type: 'business',
    gstin: '',
    pan: '',
    email: '',
    phone: '',
    mobile: '',
    website: '',
    billing_address_line1: '',
    billing_address_line2: '',
    billing_city: '',
    billing_state: '',
    billing_country: 'India',
    billing_pincode: '',
    shipping_same_as_billing: true,
    shipping_address_line1: '',
    shipping_address_line2: '',
    shipping_city: '',
    shipping_state: '',
    shipping_country: 'India',
    shipping_pincode: '',
    credit_limit: 0,
    credit_days: 0,
    opening_balance: 0,
    payment_terms: 'Net 30',
    notes: '',
  });

  const [errors, setErrors] = useState<Record<string, string>>({});

  useEffect(() => {
    if (initialData) {
      setFormData({ ...initialData });
    }
  }, [initialData]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
    const { name, value, type } = e.target;
    const checked = (e.target as HTMLInputElement).checked;

    setFormData((prev) => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : type === 'number' ? parseFloat(value) || 0 : value,
    }));
    
    // clear error for field
    if (errors[name]) {
      setErrors((prev) => ({ ...prev, [name]: '' }));
    }
  };

  const validate = () => {
    const newErrors: Record<string, string> = {};
    if (!formData.name) newErrors.name = 'Name is required';
    if (!formData.customer_type) newErrors.customer_type = 'Customer type is required';
    if (!formData.billing_country) newErrors.billing_country = 'Billing country is required';
    if (!formData.shipping_country) newErrors.shipping_country = 'Shipping country is required';
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validate()) return;
    
    try {
      await onSubmit(formData as CustomerCreate | CustomerUpdate);
    } catch (err: any) {
      // Basic extraction of API error if exists
      if (err.response?.data?.detail) {
         if (typeof err.response.data.detail === 'string') {
            setErrors({ submit: err.response.data.detail });
         } else {
            setErrors({ submit: 'Validation failed from server' });
         }
      } else {
         setErrors({ submit: 'An error occurred during save' });
      }
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {errors.submit && (
        <div className="p-3 text-sm text-red-600 bg-red-100 rounded-md">
          {errors.submit}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Core Information */}
        <div className="col-span-1 md:col-span-2 text-sm font-semibold text-gray-500 dark:text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-2 border-b pb-2">
          General Information
        </div>

        <div className="space-y-1">
          <Label htmlFor="name">Customer Name <span className="text-red-500">*</span></Label>
          <Input id="name" name="name" value={formData.name || ''} onChange={handleChange} />
          {errors.name && <p className="text-xs text-red-500">{errors.name}</p>}
        </div>

        <div className="space-y-1">
          <Label htmlFor="display_name">Display Name</Label>
          <Input id="display_name" name="display_name" value={formData.display_name || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="customer_code">Customer Code</Label>
          <Input id="customer_code" name="customer_code" value={formData.customer_code || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="customer_type">Customer Type</Label>
          <select 
            id="customer_type" 
            name="customer_type" 
            value={formData.customer_type || 'business'} 
            onChange={handleChange}
            className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <option value="business">Business (B2B)</option>
            <option value="individual">Individual (B2C)</option>
          </select>
        </div>

        <div className="space-y-1">
          <Label htmlFor="gstin">GSTIN</Label>
          <Input id="gstin" name="gstin" value={formData.gstin || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="pan">PAN</Label>
          <Input id="pan" name="pan" value={formData.pan || ''} onChange={handleChange} />
        </div>

        {/* Contact Information */}
        <div className="col-span-1 md:col-span-2 text-sm font-semibold text-gray-500 dark:text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-2 border-b pb-2 mt-4">
          Contact Details
        </div>

        <div className="space-y-1">
          <Label htmlFor="contact_person">Contact Person</Label>
          <Input id="contact_person" name="contact_person" value={formData.contact_person || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="email">Email</Label>
          <Input id="email" name="email" type="email" value={formData.email || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="mobile">Mobile</Label>
          <Input id="mobile" name="mobile" value={formData.mobile || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="alternate_mobile">Alternate Mobile</Label>
          <Input id="alternate_mobile" name="alternate_mobile" value={formData.alternate_mobile || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="phone">Phone</Label>
          <Input id="phone" name="phone" value={formData.phone || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="website">Website</Label>
          <Input id="website" name="website" value={formData.website || ''} onChange={handleChange} />
        </div>

        {/* Address Information */}
        <div className="col-span-1 md:col-span-2 text-sm font-semibold text-gray-500 dark:text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-2 border-b pb-2 mt-4">
          Billing Address
        </div>

        <div className="space-y-1 col-span-1 md:col-span-2">
          <Label htmlFor="billing_address_line1">Address Line 1</Label>
          <Input id="billing_address_line1" name="billing_address_line1" value={formData.billing_address_line1 || ''} onChange={handleChange} />
        </div>
        
        <div className="space-y-1 col-span-1 md:col-span-2">
          <Label htmlFor="billing_address_line2">Address Line 2</Label>
          <Input id="billing_address_line2" name="billing_address_line2" value={formData.billing_address_line2 || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="billing_city">City</Label>
          <Input id="billing_city" name="billing_city" value={formData.billing_city || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="billing_state">State</Label>
          <Input id="billing_state" name="billing_state" value={formData.billing_state || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="billing_country">Country</Label>
          <Input id="billing_country" name="billing_country" value={formData.billing_country || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="billing_pincode">Pincode</Label>
          <Input id="billing_pincode" name="billing_pincode" value={formData.billing_pincode || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1 col-span-1 md:col-span-2 flex items-center gap-2 my-2">
          <input 
            type="checkbox" 
            id="shipping_same_as_billing" 
            name="shipping_same_as_billing" 
            checked={formData.shipping_same_as_billing || false} 
            onChange={handleChange}
            className="w-4 h-4 rounded border-gray-300 dark:border-slate-700 text-blue-600 focus:ring-blue-500"
          />
          <Label htmlFor="shipping_same_as_billing" className="mb-0 cursor-pointer">Shipping Address same as Billing Address</Label>
        </div>

        {!formData.shipping_same_as_billing && (
          <>
            <div className="col-span-1 md:col-span-2 text-sm font-semibold text-gray-500 dark:text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-2 border-b pb-2 mt-2">
              Shipping Address
            </div>

            <div className="space-y-1 col-span-1 md:col-span-2">
              <Label htmlFor="shipping_address_line1">Shipping Line 1</Label>
              <Input id="shipping_address_line1" name="shipping_address_line1" value={formData.shipping_address_line1 || ''} onChange={handleChange} />
            </div>
            
            <div className="space-y-1 col-span-1 md:col-span-2">
              <Label htmlFor="shipping_address_line2">Shipping Line 2</Label>
              <Input id="shipping_address_line2" name="shipping_address_line2" value={formData.shipping_address_line2 || ''} onChange={handleChange} />
            </div>

            <div className="space-y-1">
              <Label htmlFor="shipping_city">Shipping City</Label>
              <Input id="shipping_city" name="shipping_city" value={formData.shipping_city || ''} onChange={handleChange} />
            </div>

            <div className="space-y-1">
              <Label htmlFor="shipping_state">Shipping State</Label>
              <Input id="shipping_state" name="shipping_state" value={formData.shipping_state || ''} onChange={handleChange} />
            </div>

            <div className="space-y-1">
              <Label htmlFor="shipping_country">Shipping Country</Label>
              <Input id="shipping_country" name="shipping_country" value={formData.shipping_country || ''} onChange={handleChange} />
            </div>

            <div className="space-y-1">
              <Label htmlFor="shipping_pincode">Shipping Pincode</Label>
              <Input id="shipping_pincode" name="shipping_pincode" value={formData.shipping_pincode || ''} onChange={handleChange} />
            </div>
          </>
        )}

        {/* Financial Information */}
        <div className="col-span-1 md:col-span-2 text-sm font-semibold text-gray-500 dark:text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-2 border-b pb-2 mt-4">
          Financial & Credit
        </div>

        <div className="space-y-1">
          <Label htmlFor="credit_limit">Credit Limit</Label>
          <Input id="credit_limit" name="credit_limit" type="number" step="0.01" value={formData.credit_limit || 0} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="credit_days">Credit Days</Label>
          <Input id="credit_days" name="credit_days" type="number" value={formData.credit_days || 0} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="opening_balance">Opening Balance</Label>
          <Input id="opening_balance" name="opening_balance" type="number" step="0.01" value={formData.opening_balance || 0} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="payment_terms">Payment Terms</Label>
          <Input id="payment_terms" name="payment_terms" value={formData.payment_terms || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1 col-span-1 md:col-span-2">
          <Label htmlFor="notes">Notes</Label>
          <textarea 
            id="notes" 
            name="notes" 
            value={formData.notes || ''} 
            onChange={handleChange}
            rows={3}
            className="flex w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
          />
        </div>

      </div>

      <div className="flex justify-end gap-3 pt-6 border-t">
        <Button type="button" variant="outline" onClick={onCancel} disabled={isLoading}>
          Cancel
        </Button>
        <Button type="submit" disabled={isLoading}>
          {isLoading ? 'Saving...' : 'Save Customer'}
        </Button>
      </div>
    </form>
  );
}
