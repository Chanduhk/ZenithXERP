export interface MasterItem {
  id: string;
  type: 'PRODUCT' | 'SERVICE';
  name: string;
  unit: string;
  price: number;
  tax_rate: number;
  product_id?: string;
  service_id?: string;
  hsn_code?: string | null;
  sku?: string | null;
  current_stock?: number;
}
