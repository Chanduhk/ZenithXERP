import { useRef, useEffect } from 'react';
import type { KeyboardEvent } from 'react';
import type { MasterItem } from './types';
import { UnifiedAutocomplete } from './UnifiedAutocomplete';
import { Trash2 } from 'lucide-react';


interface BillingGridRowProps {
  index: number;
  item: any;
  masterItems: MasterItem[];
  onChange: (index: number, field: any, value: any) => void;
  onRemove: (index: number) => void;
  onRowEnd: (index: number) => void;
  onMoveVertical: (index: number, direction: 'UP' | 'DOWN', field: string) => void;
  isNew: boolean;
  onNewFocusComplete: () => void;
}

const FIELDS = ['item', 'description', 'qty', 'uom', 'hsn', 'rate', 'gst'];

export function BillingGridRow({
  index,
  item,
  masterItems,
  onChange,
  onRemove,
  onRowEnd,
  onMoveVertical,
  isNew,
  onNewFocusComplete
}: BillingGridRowProps) {
  // Refs for all editable fields in this row
  const itemRef = useRef<HTMLInputElement>(null);
  const descRef = useRef<HTMLInputElement>(null);
  const qtyRef = useRef<HTMLInputElement>(null);
  const uomRef = useRef<HTMLInputElement>(null);
  const hsnRef = useRef<HTMLInputElement>(null);
  const rateRef = useRef<HTMLInputElement>(null);
  const gstRef = useRef<HTMLInputElement>(null);

  // Focus the first field when this row is newly added by keyboard nav
  useEffect(() => {
    if (isNew && itemRef.current) {
      // requestAnimationFrame ensures the DOM has updated
      requestAnimationFrame(() => {
        itemRef.current?.focus();
        onNewFocusComplete();
      });
    }
  }, [isNew, onNewFocusComplete]);

  const getRefForField = (field: string) => {
    switch (field) {
      case 'item': return itemRef;
      case 'description': return descRef;
      case 'qty': return qtyRef;
      case 'uom': return uomRef;
      case 'hsn': return hsnRef;
      case 'rate': return rateRef;
      case 'gst': return gstRef;
      default: return null;
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLInputElement>, currentField: string) => {
    const currentIndex = FIELDS.indexOf(currentField);

    if (e.key === 'Enter') {
      e.preventDefault();
      if (e.shiftKey) {
        // Shift + Enter: Move backward
        if (currentIndex > 0) {
          getRefForField(FIELDS[currentIndex - 1])?.current?.focus();
        } else {
          // If at first cell, move up to last cell of prev row?
          onMoveVertical(index, 'UP', FIELDS[FIELDS.length - 1]);
        }
      } else {
        // Enter: Move forward
        if (currentIndex < FIELDS.length - 1) {
          getRefForField(FIELDS[currentIndex + 1])?.current?.focus();
        } else {
          // End of row
          onRowEnd(index);
        }
      }
    } else if (e.key === 'ArrowUp') {
      // Only move vertical if it's not the autocomplete when it's open
      // The Autocomplete handles its own ArrowUp if open
      e.preventDefault();
      onMoveVertical(index, 'UP', currentField);
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      onMoveVertical(index, 'DOWN', currentField);
    }
  };

  const handleSelectMasterItem = (selected: MasterItem) => {
    // Populate row based on selected item
    onChange(index, 'product_id', selected.product_id || null);
    onChange(index, 'service_id', selected.service_id || null);
    onChange(index, 'description', selected.name);
    onChange(index, 'unit', selected.unit);
    onChange(index, 'hsn_code', selected.hsn_code || '');
    onChange(index, 'unit_price', selected.price);
    onChange(index, 'tax_rate', selected.tax_rate);
    onChange(index, 'available_stock', selected.current_stock);

    // Focus the next logical field (qty) after selection
    qtyRef.current?.focus();
  };

  const handleManualDescriptionChange = (val: string) => {
    onChange(index, 'description', val);
    // If they manually type, clear the linked IDs and reset to defaults
    // matching PySide6 `_on_text_edited` behavior.
    if (item.product_id || item.service_id) {
      onChange(index, 'product_id', null);
      onChange(index, 'service_id', null);
      onChange(index, 'unit', 'Nos');
      onChange(index, 'hsn_code', '');
      onChange(index, 'unit_price', 0);
      onChange(index, 'tax_rate', 0);
      onChange(index, 'available_stock', undefined);
    }
  };

  // The total is a preview calculation
  const total = (Number(item.quantity) * Number(item.unit_price)) * (1 + Number(item.tax_rate) / 100);

  return (
    <tr className="billing-row border-b border-slate-200 dark:border-slate-800 hover:bg-slate-50 dark:bg-slate-800/50 transition-colors group">
      <td className="px-2 py-2 w-10 text-center text-slate-400 text-xs font-mono select-none">
        {index + 1}
      </td>
      
      {/* Product / Service Search (Unified) */}
      <td className="px-2 py-1 relative">
        <UnifiedAutocomplete
          ref={itemRef}
          value={item.description}
          onChange={handleManualDescriptionChange}
          onSelect={handleSelectMasterItem}
          items={masterItems}
          onKeyDown={(e) => handleKeyDown(e, 'item')}
          placeholder="Type to search..."
          data-field="item"
        />
      </td>

      <td className="px-2 py-1 w-24 relative">
        <input
          ref={qtyRef}
          type="number"
          min="0.1"
          step="0.1"
          className={`w-full h-8 px-2 text-sm border-0 border-r border-slate-200 dark:border-slate-800 bg-transparent focus:ring-2 focus:ring-blue-500 focus:outline-none text-right ${item.product_id && item.available_stock !== undefined && Number(item.quantity) > item.available_stock ? 'text-red-600 font-bold bg-red-50' : ''}`}
          value={item.quantity === 0 ? '' : item.quantity}
          onChange={(e) => onChange(index, 'quantity', e.target.value)}
          onKeyDown={(e) => handleKeyDown(e, 'qty')}
          placeholder="0.0"
          data-field="qty"
          title={item.product_id && item.available_stock !== undefined && Number(item.quantity) > item.available_stock ? `Warning: Only ${item.available_stock} in stock` : undefined}
        />
        {item.product_id && item.available_stock !== undefined && Number(item.quantity) > item.available_stock && (
          <div className="absolute -bottom-4 right-2 text-[9px] text-red-500 font-medium whitespace-nowrap">
            Stock: {item.available_stock}
          </div>
        )}
      </td>

      <td className="px-2 py-1 w-20">
        <input
          ref={uomRef}
          type="text"
          className="w-full h-8 px-2 text-sm border-0 border-r border-slate-200 dark:border-slate-800 bg-transparent focus:ring-2 focus:ring-blue-500 focus:outline-none"
          value={item.unit}
          onChange={(e) => onChange(index, 'unit', e.target.value)}
          onKeyDown={(e) => handleKeyDown(e, 'uom')}
          placeholder="UOM"
          data-field="uom"
        />
      </td>

      <td className="px-2 py-1 w-24">
        <input
          ref={hsnRef}
          type="text"
          className="w-full h-8 px-2 text-sm border-0 border-r border-slate-200 dark:border-slate-800 bg-transparent focus:ring-2 focus:ring-blue-500 focus:outline-none"
          value={item.hsn_code || ''}
          onChange={(e) => onChange(index, 'hsn_code', e.target.value)}
          onKeyDown={(e) => handleKeyDown(e, 'hsn')}
          placeholder="HSN"
          data-field="hsn"
        />
      </td>

      <td className="px-2 py-1 w-32">
        <input
          ref={rateRef}
          type="number"
          min="0"
          step="0.01"
          className="w-full h-8 px-2 text-sm border-0 border-r border-slate-200 dark:border-slate-800 bg-transparent focus:ring-2 focus:ring-blue-500 focus:outline-none text-right font-mono"
          value={item.unit_price === 0 ? '' : item.unit_price}
          onChange={(e) => onChange(index, 'unit_price', e.target.value)}
          onKeyDown={(e) => handleKeyDown(e, 'rate')}
          placeholder="0.00"
          data-field="rate"
        />
      </td>

      <td className="px-2 py-1 w-20">
        <input
          ref={gstRef}
          type="number"
          min="0"
          step="0.1"
          className="w-full h-8 px-2 text-sm border-0 bg-transparent focus:ring-2 focus:ring-blue-500 focus:outline-none text-right"
          value={item.tax_rate === 0 ? '' : item.tax_rate}
          onChange={(e) => onChange(index, 'tax_rate', e.target.value)}
          onKeyDown={(e) => handleKeyDown(e, 'gst')}
          placeholder="18"
          data-field="gst"
        />
      </td>

      <td className="px-4 py-2 w-32 text-right font-mono text-sm text-slate-700 dark:text-slate-300 bg-slate-50 dark:bg-slate-800/50/50">
        {total > 0 ? total.toFixed(2) : '-'}
      </td>

      <td className="px-2 py-1 w-10 text-center">
        <button
          type="button"
          onClick={() => onRemove(index)}
          className="text-slate-300 hover:text-red-500 transition-colors focus:outline-none focus:ring-2 focus:ring-red-500 rounded p-1"
          tabIndex={-1}
        >
          <Trash2 className="h-4 w-4" />
        </button>
      </td>
    </tr>
  );
}
