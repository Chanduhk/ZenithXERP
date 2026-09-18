import React, { useState, useEffect } from 'react';
import type { Service, ServiceCreate, ServiceUpdate } from '../../types/masterData';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

interface ServiceFormProps {
  initialData?: Service;
  onSubmit: (data: ServiceCreate | ServiceUpdate) => Promise<void>;
  onCancel: () => void;
  isLoading?: boolean;
}

export function ServiceForm({ initialData, onSubmit, onCancel, isLoading }: ServiceFormProps) {
  const [formData, setFormData] = useState<Partial<Service>>({
    name: '',
    sac_code: '',
    description: '',
    category: '',
    unit_of_measure: 'Hours',
    cost_price: 0,
    selling_price: 0,
    tax_rate: 18.0,
    tax_type: 'exclusive',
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
    if (!formData.unit_of_measure) newErrors.unit_of_measure = 'Unit is required';
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validate()) return;
    
    try {
      await onSubmit(formData as ServiceCreate | ServiceUpdate);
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

      <div className="grid grid-cols-1 gap-4">
        <div className="space-y-1">
          <Label htmlFor="name">Service Name <span className="text-red-500">*</span></Label>
          <Input id="name" name="name" value={formData.name || ''} onChange={handleChange} />
          {errors.name && <p className="text-xs text-red-500">{errors.name}</p>}
        </div>

        <div className="space-y-1">
          <Label htmlFor="category">Category</Label>
          <Input id="category" name="category" value={formData.category || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="description">Description</Label>
          <Input id="description" name="description" value={formData.description || ''} onChange={handleChange} />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
          <div className="col-span-1 md:col-span-2 text-sm font-semibold text-gray-500 dark:text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-2 border-b pb-2">
            Pricing & Taxation
          </div>

          <div className="space-y-1">
            <Label htmlFor="cost_price">Cost Price</Label>
            <Input id="cost_price" name="cost_price" type="number" step="0.01" value={formData.cost_price || 0} onChange={handleChange} />
          </div>

          <div className="space-y-1">
            <Label htmlFor="selling_price">Selling Price</Label>
            <Input id="selling_price" name="selling_price" type="number" step="0.01" value={formData.selling_price || 0} onChange={handleChange} />
          </div>

          <div className="space-y-1">
            <Label htmlFor="tax_rate">Tax Rate (%)</Label>
            <Input id="tax_rate" name="tax_rate" type="number" step="0.01" value={formData.tax_rate || 0} onChange={handleChange} />
          </div>

          <div className="space-y-1">
            <Label htmlFor="tax_type">Tax Type</Label>
            <select 
              id="tax_type" 
              name="tax_type" 
              value={formData.tax_type || 'exclusive'} 
              onChange={handleChange}
              className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <option value="exclusive">Exclusive</option>
              <option value="inclusive">Inclusive</option>
            </select>
          </div>

          <div className="space-y-1">
            <Label htmlFor="sac_code">SAC Code</Label>
            <Input id="sac_code" name="sac_code" value={formData.sac_code || ''} onChange={handleChange} />
          </div>

          <div className="space-y-1">
            <Label htmlFor="unit_of_measure">Unit of Measure</Label>
            <Input id="unit_of_measure" name="unit_of_measure" value={formData.unit_of_measure || ''} onChange={handleChange} />
            {errors.unit_of_measure && <p className="text-xs text-red-500">{errors.unit_of_measure}</p>}
          </div>
        </div>

      </div>

      <div className="flex justify-end gap-3 pt-6 border-t">
        <Button type="button" variant="outline" onClick={onCancel} disabled={isLoading}>
          Cancel
        </Button>
        <Button type="submit" disabled={isLoading}>
          {isLoading ? 'Saving...' : 'Save Service'}
        </Button>
      </div>
    </form>
  );
}
