export interface Customer {
  id: string;
  company_id: string;
  is_active: boolean;
  name: string;
  display_name?: string | null;
  customer_code?: string | null;
  contact_person?: string | null;
  alternate_mobile?: string | null;
  customer_type: string;
  gstin?: string | null;
  pan?: string | null;
  email?: string | null;
  phone?: string | null;
  mobile?: string | null;
  website?: string | null;
  billing_address_line1?: string | null;
  billing_address_line2?: string | null;
  billing_city?: string | null;
  billing_state?: string | null;
  billing_country: string;
  billing_pincode?: string | null;
  shipping_same_as_billing: boolean;
  shipping_address_line1?: string | null;
  shipping_address_line2?: string | null;
  shipping_city?: string | null;
  shipping_state?: string | null;
  shipping_country: string;
  shipping_pincode?: string | null;
  credit_limit?: number | null;
  credit_days: number;
  opening_balance: number;
  payment_terms?: string | null;
  notes?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface CustomerCreate extends Omit<Customer, 'id' | 'company_id' | 'is_active' | 'created_at' | 'updated_at'> {}
export interface CustomerUpdate extends Partial<CustomerCreate> {}

export interface Vendor {
  id: string;
  company_id: string;
  is_active: boolean;
  name: string;
  display_name?: string | null;
  vendor_code?: string | null;
  contact_person?: string | null;
  alternate_mobile?: string | null;
  vendor_type: string;
  gstin?: string | null;
  pan?: string | null;
  email?: string | null;
  phone?: string | null;
  mobile?: string | null;
  website?: string | null;
  address_line1?: string | null;
  address_line2?: string | null;
  city?: string | null;
  state?: string | null;
  country: string;
  pincode?: string | null;
  payment_terms?: string | null;
  opening_balance: number;
  notes?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface VendorCreate extends Omit<Vendor, 'id' | 'company_id' | 'is_active' | 'created_at' | 'updated_at'> {}
export interface VendorUpdate extends Partial<VendorCreate> {}

export interface Product {
  id: string;
  company_id: string;
  is_active: boolean;
  current_stock: number;
  name: string;
  sku?: string | null;
  barcode?: string | null;
  brand?: string | null;
  manufacturer?: string | null;
  manufacturer_part_number?: string | null;
  location?: string | null;
  rack_shelf_number?: string | null;
  image_path?: string | null;
  hsn_code?: string | null;
  description?: string | null;
  category?: string | null;
  unit_of_measure: string;
  purchase_price: number;
  selling_price: number;
  tax_rate: number;
  tax_type: string;
  track_inventory: boolean;
  opening_stock: number;
  reorder_level: number;
  maximum_stock: number;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface ProductCreate extends Omit<Product, 'id' | 'company_id' | 'is_active' | 'current_stock' | 'created_at' | 'updated_at'> {}
export interface ProductUpdate extends Partial<ProductCreate> {
  current_stock?: number | null;
}

export interface Service {
  id: string;
  company_id: string;
  is_active: boolean;
  name: string;
  sac_code?: string | null;
  description?: string | null;
  category?: string | null;
  unit_of_measure: string;
  cost_price: number;
  selling_price: number;
  tax_rate: number;
  tax_type: string;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface ServiceCreate extends Omit<Service, 'id' | 'company_id' | 'is_active' | 'created_at' | 'updated_at'> {}
export interface ServiceUpdate extends Partial<ServiceCreate> {}
