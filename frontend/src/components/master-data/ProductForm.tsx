import React, { useState, useEffect } from 'react';
import type { Product, ProductCreate, ProductUpdate } from '../../types/masterData';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

interface ProductFormProps {
  initialData?: Product;
  onSubmit: (data: ProductCreate | ProductUpdate) => Promise<void>;
  onCancel: () => void;
  isLoading?: boolean;
}

export function ProductForm({ initialData, onSubmit, onCancel, isLoading }: ProductFormProps) {
  const [formData, setFormData] = useState<Partial<Product>>({
    name: '',
    sku: '',
    barcode: '',
    brand: '',
    manufacturer: '',
    manufacturer_part_number: '',
    location: '',
    rack_shelf_number: '',
    image_path: '',
    hsn_code: '',
    description: '',
    category: '',
    unit_of_measure: 'Nos',
    purchase_price: 0,
    selling_price: 0,
    tax_rate: 18.0,
    tax_type: 'exclusive',
    track_inventory: true,
    opening_stock: 0,
    reorder_level: 0,
    maximum_stock: 0,
    current_stock: 0, // Used for update only if needed, omitted from Create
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
      // Remove current_stock if creating
      const submitData = { ...formData };
      if (!initialData) {
        delete submitData.current_stock;
      }
      
      await onSubmit(submitData as ProductCreate | ProductUpdate);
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
        {/* Basic Information */}
        <div className="col-span-1 md:col-span-2 text-sm font-semibold text-gray-500 dark:text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-2 border-b pb-2">
          Basic Information
        </div>

        <div className="space-y-1 col-span-1 md:col-span-2">
          <Label htmlFor="name">Product Name <span className="text-red-500">*</span></Label>
          <Input id="name" name="name" value={formData.name || ''} onChange={handleChange} />
          {errors.name && <p className="text-xs text-red-500">{errors.name}</p>}
        </div>

        <div className="space-y-1">
          <Label htmlFor="sku">SKU</Label>
          <Input id="sku" name="sku" value={formData.sku || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="barcode">Barcode</Label>
          <Input id="barcode" name="barcode" value={formData.barcode || ''} onChange={handleChange} />
        </div>
        
        <div className="space-y-1">
          <Label htmlFor="category">Category</Label>
          <Input id="category" name="category" value={formData.category || ''} onChange={handleChange} />
        </div>
        
        <div className="space-y-1">
          <Label htmlFor="brand">Brand</Label>
          <Input id="brand" name="brand" value={formData.brand || ''} onChange={handleChange} />
        </div>
        
        <div className="space-y-1">
          <Label htmlFor="manufacturer">Manufacturer</Label>
          <Input id="manufacturer" name="manufacturer" value={formData.manufacturer || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="manufacturer_part_number">Manufacturer Part No.</Label>
          <Input id="manufacturer_part_number" name="manufacturer_part_number" value={formData.manufacturer_part_number || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1 col-span-1 md:col-span-2">
          <Label htmlFor="description">Description</Label>
          <Input id="description" name="description" value={formData.description || ''} onChange={handleChange} />
        </div>

        {/* Pricing & Taxation */}
        <div className="col-span-1 md:col-span-2 text-sm font-semibold text-gray-500 dark:text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-2 border-b pb-2 mt-4">
          Pricing & Taxation
        </div>

        <div className="space-y-1">
          <Label htmlFor="purchase_price">Purchase Price</Label>
          <Input id="purchase_price" name="purchase_price" type="number" step="0.01" value={formData.purchase_price || 0} onChange={handleChange} />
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
          <Label htmlFor="hsn_code">HSN Code</Label>
          <Input id="hsn_code" name="hsn_code" value={formData.hsn_code || ''} onChange={handleChange} />
        </div>

        <div className="space-y-1">
          <Label htmlFor="unit_of_measure">Unit of Measure</Label>
          <Input id="unit_of_measure" name="unit_of_measure" value={formData.unit_of_measure || ''} onChange={handleChange} />
          {errors.unit_of_measure && <p className="text-xs text-red-500">{errors.unit_of_measure}</p>}
        </div>

        {/* Inventory */}
        <div className="col-span-1 md:col-span-2 text-sm font-semibold text-gray-500 dark:text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-2 border-b pb-2 mt-4">
          Inventory Control
        </div>
        
        <div className="space-y-1 col-span-1 md:col-span-2 flex items-center gap-2 my-2">
          <input 
            type="checkbox" 
            id="track_inventory" 
            name="track_inventory" 
            checked={formData.track_inventory || false} 
            onChange={handleChange}
            className="w-4 h-4 rounded border-gray-300 dark:border-slate-700 text-blue-600 focus:ring-blue-500"
          />
          <Label htmlFor="track_inventory" className="mb-0 cursor-pointer">Track Inventory</Label>
        </div>

        {formData.track_inventory && (
          <>
            <div className="space-y-1">
              <Label htmlFor="opening_stock">Opening Stock</Label>
              <Input id="opening_stock" name="opening_stock" type="number" step="0.01" value={formData.opening_stock || 0} onChange={handleChange} disabled={!!initialData} />
              {!!initialData && <p className="text-xs text-gray-500 dark:text-gray-400 dark:text-gray-500">Opening stock cannot be modified after creation.</p>}
            </div>

            <div className="space-y-1">
              <Label htmlFor="reorder_level">Reorder Level</Label>
              <Input id="reorder_level" name="reorder_level" type="number" step="0.01" value={formData.reorder_level || 0} onChange={handleChange} />
            </div>

            <div className="space-y-1">
              <Label htmlFor="maximum_stock">Maximum Stock</Label>
              <Input id="maximum_stock" name="maximum_stock" type="number" step="0.01" value={formData.maximum_stock || 0} onChange={handleChange} />
            </div>
            
            <div className="space-y-1">
              <Label htmlFor="location">Location / Warehouse</Label>
              <Input id="location" name="location" value={formData.location || ''} onChange={handleChange} />
            </div>

            <div className="space-y-1">
              <Label htmlFor="rack_shelf_number">Rack/Shelf</Label>
              <Input id="rack_shelf_number" name="rack_shelf_number" value={formData.rack_shelf_number || ''} onChange={handleChange} />
            </div>
          </>
        )}

      </div>

      <div className="flex justify-end gap-3 pt-6 border-t">
        <Button type="button" variant="outline" onClick={onCancel} disabled={isLoading}>
          Cancel
        </Button>
        <Button type="submit" disabled={isLoading}>
          {isLoading ? 'Saving...' : 'Save Product'}
        </Button>
      </div>
    </form>
  );
}
