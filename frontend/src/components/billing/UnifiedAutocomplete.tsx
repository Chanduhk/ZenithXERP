import { useState, useRef, useEffect, forwardRef } from 'react';
import { createPortal } from 'react-dom';
import type { KeyboardEvent } from 'react';
import type { MasterItem } from './types';
import { Package, Briefcase } from 'lucide-react';

interface UnifiedAutocompleteProps {
  value: string;
  items: MasterItem[];
  onChange: (value: string) => void;
  onSelect: (item: MasterItem) => void;
  onKeyDown?: (e: KeyboardEvent<HTMLInputElement>) => void;
  placeholder?: string;
  'data-field'?: string;
}

export const UnifiedAutocomplete = forwardRef<HTMLInputElement, UnifiedAutocompleteProps>(
  ({ value, items, onChange, onSelect, onKeyDown, placeholder = 'Search product or service...', 'data-field': dataField }, ref) => {
    const [isOpen, setIsOpen] = useState(false);
    const [selectedIndex, setSelectedIndex] = useState(0);
    const wrapperRef = useRef<HTMLDivElement>(null);
    const listboxRef = useRef<HTMLUListElement>(null);
    const [dropdownStyle, setDropdownStyle] = useState<{ top: number; left: number; width: number } | null>(null);

    // Separate and group filtered items
    const filteredProducts = value 
      ? items.filter(item => item.type === 'PRODUCT' && item.name.toLowerCase().includes(value.toLowerCase())).slice(0, 10)
      : items.filter(item => item.type === 'PRODUCT').slice(0, 10);
      
    const filteredServices = value 
      ? items.filter(item => item.type === 'SERVICE' && item.name.toLowerCase().includes(value.toLowerCase())).slice(0, 10)
      : items.filter(item => item.type === 'SERVICE').slice(0, 10);

    const filteredItems = [...filteredProducts, ...filteredServices];

    // Update dropdown position
    useEffect(() => {
      if (isOpen && wrapperRef.current) {
        const rect = wrapperRef.current.getBoundingClientRect();
        setDropdownStyle({
          top: rect.bottom + window.scrollY + 4,
          left: rect.left + window.scrollX,
          width: Math.max(450, rect.width)
        });
      }
    }, [isOpen, value, filteredItems.length]);

    useEffect(() => {
      // Reset selected index when items change
      setSelectedIndex(0);
    }, [filteredItems.length]);

    useEffect(() => {
      // Close dropdown when clicking outside
      const handleClickOutside = (event: MouseEvent) => {
        if (
          wrapperRef.current && 
          !wrapperRef.current.contains(event.target as Node) &&
          listboxRef.current &&
          !listboxRef.current.contains(event.target as Node)
        ) {
          setIsOpen(false);
        }
      };

      document.addEventListener('mousedown', handleClickOutside);
      return () => {
        document.removeEventListener('mousedown', handleClickOutside);
      };
    }, []);

    // Ensure selected item is visible in scroll area
    useEffect(() => {
      if (isOpen && listboxRef.current && listboxRef.current.children[selectedIndex]) {
        const element = listboxRef.current.children[selectedIndex] as HTMLElement;
        const listbox = listboxRef.current;
        
        const elementTop = element.offsetTop;
        const elementBottom = elementTop + element.offsetHeight;
        const listboxTop = listbox.scrollTop;
        const listboxBottom = listboxTop + listbox.clientHeight;

        if (elementBottom > listboxBottom) {
          listbox.scrollTop = elementBottom - listbox.clientHeight;
        } else if (elementTop < listboxTop) {
          listbox.scrollTop = elementTop;
        }
      }
    }, [selectedIndex, isOpen]);

    const handleKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
      if (e.key === 'ArrowDown') {
        if (!isOpen) {
          setIsOpen(true);
        } else {
          e.preventDefault(); // Prevent cursor movement
          setSelectedIndex((prev) => (prev < filteredItems.length - 1 ? prev + 1 : prev));
        }
      } else if (e.key === 'ArrowUp') {
        if (isOpen) {
          e.preventDefault(); // Prevent cursor movement
          setSelectedIndex((prev) => (prev > 0 ? prev - 1 : 0));
        } else {
          // If closed, might want to pass to grid to move row up
          onKeyDown?.(e);
        }
      } else if (e.key === 'Enter') {
        if (isOpen && filteredItems.length > 0) {
          e.preventDefault();
          onSelect(filteredItems[selectedIndex]);
          setIsOpen(false);
        } else {
          // Pass Enter to grid for next cell logic
          onKeyDown?.(e);
        }
      } else if (e.key === 'Escape') {
        if (isOpen) {
          e.preventDefault();
          setIsOpen(false);
        } else {
          onKeyDown?.(e);
        }
      } else if (e.key === 'Tab') {
        if (isOpen) setIsOpen(false);
        onKeyDown?.(e);
      } else {
        // Any other key, pass to grid (like Shift+Enter)
        onKeyDown?.(e);
      }
    };

    const handleSelect = (item: MasterItem) => {
      onSelect(item);
      setIsOpen(false);
    };

    const handleFocus = () => {
      setIsOpen(true);
    };

    return (
      <div className="relative w-full" ref={wrapperRef}>
        <input
          ref={ref}
          type="text"
          className="w-full h-8 px-2 text-sm border-0 border-r border-slate-200 dark:border-slate-800 bg-transparent focus:ring-2 focus:ring-blue-500 focus:z-10 focus:outline-none"
          value={value}
          onChange={(e) => {
            onChange(e.target.value);
            setIsOpen(true);
          }}
          onKeyDown={handleKeyDown}
          onFocus={handleFocus}
          placeholder={placeholder}
          autoComplete="off"
          role="combobox"
          aria-expanded={isOpen}
          aria-controls="autocomplete-listbox"
          aria-activedescendant={isOpen && filteredItems.length > 0 ? `item-${selectedIndex}` : undefined}
          data-field={dataField}
        />

        {isOpen && dropdownStyle && createPortal(
          <ul
            id="autocomplete-listbox"
            ref={listboxRef}
            style={{
              top: `${dropdownStyle.top}px`,
              left: `${dropdownStyle.left}px`,
              width: `${dropdownStyle.width}px`,
            }}
            className="absolute z-50 max-h-80 overflow-auto bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 shadow-xl rounded-md py-1"
            role="listbox"
          >
            {filteredItems.length === 0 ? (
              <li className="px-4 py-2 text-sm text-slate-500 dark:text-slate-400 text-center">No results found</li>
            ) : (
              <>
                {filteredProducts.length > 0 && (
                  <li className="px-3 py-1.5 text-xs font-bold text-slate-500 dark:text-slate-400 bg-slate-50 dark:bg-slate-800/50 uppercase tracking-wider sticky top-0 border-b border-slate-100 z-10">
                    Products
                  </li>
                )}
                {filteredProducts.map((item) => {
                  const index = filteredItems.indexOf(item);
                  return (
                    <li
                      key={`prod-${item.id}`}
                      id={`item-${index}`}
                      role="option"
                      aria-selected={index === selectedIndex}
                      className={`px-3 py-2 border-b border-slate-100 cursor-pointer flex flex-col ${
                        index === selectedIndex ? 'bg-blue-50' : 'hover:bg-slate-50 dark:bg-slate-800/50'
                      }`}
                      onClick={() => handleSelect(item)}
                      onMouseEnter={() => setSelectedIndex(index)}
                    >
                      <div className="flex justify-between items-start w-full">
                        <span className="font-medium text-sm text-slate-800 dark:text-slate-200">{item.name}</span>
                        <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium bg-emerald-100 text-emerald-800 shrink-0 ml-2">
                          <Package size={10} className="mr-1" /> Product
                        </span>
                      </div>
                      <div className="flex flex-wrap items-center text-xs text-slate-500 dark:text-slate-400 mt-1 gap-x-3 gap-y-1">
                        {item.sku && <span><span className="font-medium">SKU:</span> {item.sku}</span>}
                        {item.hsn_code && <span><span className="font-medium">HSN:</span> {item.hsn_code}</span>}
                        <span><span className="font-medium">Rate:</span> ₹{item.price.toFixed(2)}</span>
                        <span><span className="font-medium">GST:</span> {item.tax_rate}%</span>
                        <span><span className="font-medium">UOM:</span> {item.unit}</span>
                        {item.current_stock !== undefined && (
                          <span className={item.current_stock > 0 ? "text-emerald-600 font-medium" : "text-rose-600 font-medium"}>
                            Stock: {item.current_stock}
                          </span>
                        )}
                      </div>
                    </li>
                  );
                })}

                {filteredServices.length > 0 && (
                  <li className="px-3 py-1.5 text-xs font-bold text-slate-500 dark:text-slate-400 bg-slate-50 dark:bg-slate-800/50 uppercase tracking-wider sticky border-b border-t border-slate-100 z-10" style={{ top: filteredProducts.length > 0 ? '28px' : '0' }}>
                    Services
                  </li>
                )}
                {filteredServices.map((item) => {
                  const index = filteredItems.indexOf(item);
                  return (
                    <li
                      key={`srv-${item.id}`}
                      id={`item-${index}`}
                      role="option"
                      aria-selected={index === selectedIndex}
                      className={`px-3 py-2 border-b border-slate-100 cursor-pointer flex flex-col ${
                        index === selectedIndex ? 'bg-blue-50' : 'hover:bg-slate-50 dark:bg-slate-800/50'
                      }`}
                      onClick={() => handleSelect(item)}
                      onMouseEnter={() => setSelectedIndex(index)}
                    >
                      <div className="flex justify-between items-start w-full">
                        <span className="font-medium text-sm text-slate-800 dark:text-slate-200">{item.name}</span>
                        <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium bg-amber-100 text-amber-800 shrink-0 ml-2">
                          <Briefcase size={10} className="mr-1" /> Service
                        </span>
                      </div>
                      <div className="flex flex-wrap items-center text-xs text-slate-500 dark:text-slate-400 mt-1 gap-x-3 gap-y-1">
                        {item.hsn_code && <span><span className="font-medium">SAC:</span> {item.hsn_code}</span>}
                        <span><span className="font-medium">Rate:</span> ₹{item.price.toFixed(2)}</span>
                        <span><span className="font-medium">GST:</span> {item.tax_rate}%</span>
                        <span><span className="font-medium">UOM:</span> {item.unit}</span>
                      </div>
                    </li>
                  );
                })}
              </>
            )}
          </ul>,
          document.body
        )}
      </div>
    );
  }
);
UnifiedAutocomplete.displayName = 'UnifiedAutocomplete';
