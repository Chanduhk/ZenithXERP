import React, { useState, useEffect } from 'react';
import type { Vendor, VendorCreate, VendorUpdate } from '../../types/masterData';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

interface VendorFormProps {
  initialData?: Vendor;
  onSubmit: (data: VendorCreate | VendorUpdate) => Promise<void>;
  onCancel: () => void;
  isLoading?: boolean;
}

export function VendorForm({ initialData, onSubmit, onCancel, isLoading }: VendorFormProps) {
  const [formData, setFormData] = useState<Partial<Vendor>>({
    name: '',
    display_name: '',
    vendor_code: '',
    contact_person: '',
    alternate_mobile: '',
    vendor_type: 'supplier',
    gstin: '',
    pan: '',
    email: '',
    phone: '',
    mobile: '',
    website: '',
    address_line1: '',
    address_line2: '',
    city: '',
    state: '',
    country: 'India',
    pincode: '',
    payment_terms: 'Net 30',
    opening_balance: 0,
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
    
    if (errors[name]) {
      setErrors((prev) => ({ ...prev, [name]: '' }));
    }
  };

  const validate = () => {
    const newErrors: Record<string, string> = {};
    if (!formData.name) newErrors.name = 'Name is required';
    if (!formData.vendor_type) newErrors.vendor_type = 'Vendor type is required';
    if (!formData.country) newErrors.country = 'Country is required';
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validate()) return;
    
    try {
      await onSubmit(formData as VendorCreate | VendorUpdate);
    } catch (err: any) {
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
          <Label htmlFor="name">Vendor Name <span className="text-red-500">*</span></Label>
          <Input id="name" name="name" value={formData.name || ''} onChange={handleChange} />
          {errors.name && <p className="text-xs text-red-500">{errors.name}</p>}
        </div>

        <div className="space-y-1">
          <Label htmlFor="display_name">Display Name</Label>
          <Input id="display_name" name="display_name" value={formData.display_name || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="vendor_code">Vendor Code</Label>
          <Input id="vendor_code" name="vendor_code" value={formData.vendor_code || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="vendor_type">Vendor Type</Label>
          <select 
            id="vendor_type" 
            name="vendor_type" 
            value={formData.vendor_type || 'supplier'} 
            onChange={handleChange}
            className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <option value="supplier">Supplier</option>
            <option value="contractor">Contractor</option>
            <option value="service_provider">Service Provider</option>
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

        <div className="space-y-1 col-span-1 md:col-span-2">
          <Label htmlFor="website">Website</Label>
          <Input id="website" name="website" value={formData.website || ''} onChange={handleChange} />
        </div>

        {/* Address Information */}
        <div className="col-span-1 md:col-span-2 text-sm font-semibold text-gray-500 dark:text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-2 border-b pb-2 mt-4">
          Address
        </div>

        <div className="space-y-1 col-span-1 md:col-span-2">
          <Label htmlFor="address_line1">Address Line 1</Label>
          <Input id="address_line1" name="address_line1" value={formData.address_line1 || ''} onChange={handleChange} />
        </div>
        
        <div className="space-y-1 col-span-1 md:col-span-2">
          <Label htmlFor="address_line2">Address Line 2</Label>
          <Input id="address_line2" name="address_line2" value={formData.address_line2 || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="city">City</Label>
          <Input id="city" name="city" value={formData.city || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="state">State</Label>
          <Input id="state" name="state" value={formData.state || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="country">Country</Label>
          <Input id="country" name="country" value={formData.country || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="pincode">Pincode</Label>
          <Input id="pincode" name="pincode" value={formData.pincode || ''} onChange={handleChange} />
        </div>

        {/* Financial Information */}
        <div className="col-span-1 md:col-span-2 text-sm font-semibold text-gray-500 dark:text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-2 border-b pb-2 mt-4">
          Financial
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
          {isLoading ? 'Saving...' : 'Save Vendor'}
        </Button>
      </div>
    </form>
  );
}
