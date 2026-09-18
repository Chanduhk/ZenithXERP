import { useState } from 'react';
import { Calculator, X, Percent, TrendingUp, Tags } from 'lucide-react';

export function FinancialCalculator() {
  const [isOpen, setIsOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<'gst' | 'margin' | 'discount'>('gst');

  // GST State
  const [gstBase, setGstBase] = useState<string>('');
  const [gstRate, setGstRate] = useState<string>('18');
  const [gstMode, setGstMode] = useState<'forward' | 'reverse'>('forward'); // forward: Add GST, reverse: Extract GST
  const [gstTotal, setGstTotal] = useState<number | null>(null);
  const [gstAmount, setGstAmount] = useState<number | null>(null);

  // Margin State
  const [marginCost, setMarginCost] = useState<string>('');
  const [marginPercent, setMarginPercent] = useState<string>('');
  const [marginPrice, setMarginPrice] = useState<number | null>(null);
  const [marginProfit, setMarginProfit] = useState<number | null>(null);

  // Discount State
  const [discAmount, setDiscAmount] = useState<string>('');
  const [discValue, setDiscValue] = useState<string>('');
  const [discType, setDiscType] = useState<'percent' | 'flat'>('percent');
  const [discFinal, setDiscFinal] = useState<number | null>(null);

  // Handlers
  const calculateGst = () => {
    const base = parseFloat(gstBase);
    const rate = parseFloat(gstRate);
    if (isNaN(base) || isNaN(rate)) {
      setGstTotal(null);
      setGstAmount(null);
      return;
    }

    if (gstMode === 'forward') {
      const tax = base * (rate / 100);
      setGstAmount(tax);
      setGstTotal(base + tax);
    } else {
      // Base = Total / (1 + Rate/100)
      const taxBase = base / (1 + rate / 100);
      const tax = base - taxBase;
      setGstAmount(tax);
      setGstTotal(taxBase); // Here 'total' holds the taxBase for reverse
    }
  };

  const calculateMargin = () => {
    const cost = parseFloat(marginCost);
    const margin = parseFloat(marginPercent);
    if (isNaN(cost) || isNaN(margin) || margin >= 100) {
      setMarginPrice(null);
      setMarginProfit(null);
      return;
    }
    // Price = Cost / (1 - Margin%)
    const price = cost / (1 - margin / 100);
    setMarginPrice(price);
    setMarginProfit(price - cost);
  };

  const calculateDiscount = () => {
    const amt = parseFloat(discAmount);
    const val = parseFloat(discValue);
    if (isNaN(amt) || isNaN(val)) {
      setDiscFinal(null);
      return;
    }

    if (discType === 'percent') {
      setDiscFinal(amt - (amt * (val / 100)));
    } else {
      setDiscFinal(amt - val);
    }
  };

  if (!isOpen) {
    return (
      <button
        onClick={() => setIsOpen(true)}
        className="fixed bottom-6 right-6 p-4 bg-blue-600 text-white rounded-full shadow-lg hover:bg-blue-700 hover:scale-105 transition-all z-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
        title="Financial Calculator"
      >
        <Calculator size={24} />
      </button>
    );
  }

  return (
    <div className="fixed bottom-6 right-6 w-80 bg-white dark:bg-[#111827] rounded-xl shadow-2xl border border-slate-200 dark:border-slate-800 z-50 overflow-hidden flex flex-col transition-all">
      {/* Header */}
      <div className="bg-slate-900 text-white p-4 flex justify-between items-center">
        <div className="flex items-center space-x-2">
          <Calculator size={18} />
          <span className="font-semibold text-sm">ERP Calculator</span>
        </div>
        <button onClick={() => setIsOpen(false)} className="text-slate-400 hover:text-white focus:outline-none">
          <X size={18} />
        </button>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/50 text-sm">
        <button
          className={`flex-1 py-2 flex justify-center items-center ${activeTab === 'gst' ? 'bg-white dark:bg-[#111827] border-b-2 border-blue-600 text-blue-600 font-medium' : 'text-slate-500 dark:text-slate-400 hover:bg-slate-100'}`}
          onClick={() => setActiveTab('gst')}
        >
          <Percent size={14} className="mr-1" /> GST
        </button>
        <button
          className={`flex-1 py-2 flex justify-center items-center ${activeTab === 'margin' ? 'bg-white dark:bg-[#111827] border-b-2 border-blue-600 text-blue-600 font-medium' : 'text-slate-500 dark:text-slate-400 hover:bg-slate-100'}`}
          onClick={() => setActiveTab('margin')}
        >
          <TrendingUp size={14} className="mr-1" /> Margin
        </button>
        <button
          className={`flex-1 py-2 flex justify-center items-center ${activeTab === 'discount' ? 'bg-white dark:bg-[#111827] border-b-2 border-blue-600 text-blue-600 font-medium' : 'text-slate-500 dark:text-slate-400 hover:bg-slate-100'}`}
          onClick={() => setActiveTab('discount')}
        >
          <Tags size={14} className="mr-1" /> Disc
        </button>
      </div>

      {/* Content */}
      <div className="p-4 bg-white dark:bg-[#111827] flex-1 overflow-y-auto" style={{ maxHeight: '400px' }}>
        
        {/* GST CALCULATOR */}
        {activeTab === 'gst' && (
          <div className="space-y-4">
            <div className="flex bg-slate-100 p-1 rounded-md text-xs">
              <button 
                className={`flex-1 py-1 rounded ${gstMode === 'forward' ? 'bg-white dark:bg-[#111827] shadow-sm font-medium text-slate-800 dark:text-slate-200' : 'text-slate-500 dark:text-slate-400'}`}
                onClick={() => setGstMode('forward')}
              >Add GST</button>
              <button 
                className={`flex-1 py-1 rounded ${gstMode === 'reverse' ? 'bg-white dark:bg-[#111827] shadow-sm font-medium text-slate-800 dark:text-slate-200' : 'text-slate-500 dark:text-slate-400'}`}
                onClick={() => setGstMode('reverse')}
              >Extract GST</button>
            </div>
            
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">
                {gstMode === 'forward' ? 'Base Amount' : 'Total Amount (Incl. GST)'}
              </label>
              <input
                type="number"
                value={gstBase}
                onChange={(e) => setGstBase(e.target.value)}
                onKeyUp={calculateGst}
                onBlur={calculateGst}
                className="w-full border border-slate-300 rounded p-2 text-sm focus:ring-blue-500 focus:border-blue-500"
                placeholder="e.g. 1000"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">GST Rate (%)</label>
              <select
                value={gstRate}
                onChange={(e) => { setGstRate(e.target.value); setTimeout(calculateGst, 0); }}
                className="w-full border border-slate-300 rounded p-2 text-sm focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="0">0%</option>
                <option value="5">5%</option>
                <option value="12">12%</option>
                <option value="18">18%</option>
                <option value="28">28%</option>
              </select>
            </div>

            {gstTotal !== null && (
              <div className="mt-4 p-3 bg-blue-50 border border-blue-100 rounded-md">
                <div className="flex justify-between text-xs text-slate-600 dark:text-slate-400 mb-1">
                  <span>Tax Amount:</span>
                  <span className="font-mono">₹{gstAmount?.toFixed(2)}</span>
                </div>
                <div className="flex justify-between text-sm font-semibold text-slate-900 dark:text-white border-t border-blue-200 pt-1 mt-1">
                  <span>{gstMode === 'forward' ? 'Total Amount:' : 'Base Amount:'}</span>
                  <span className="font-mono">₹{gstTotal?.toFixed(2)}</span>
                </div>
              </div>
            )}
          </div>
        )}

        {/* MARGIN CALCULATOR */}
        {activeTab === 'margin' && (
          <div className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">Cost Price</label>
              <input
                type="number"
                value={marginCost}
                onChange={(e) => setMarginCost(e.target.value)}
                onKeyUp={calculateMargin}
                onBlur={calculateMargin}
                className="w-full border border-slate-300 rounded p-2 text-sm focus:ring-blue-500 focus:border-blue-500"
                placeholder="e.g. 1000"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">Desired Margin (%)</label>
              <input
                type="number"
                value={marginPercent}
                onChange={(e) => setMarginPercent(e.target.value)}
                onKeyUp={calculateMargin}
                onBlur={calculateMargin}
                className="w-full border border-slate-300 rounded p-2 text-sm focus:ring-blue-500 focus:border-blue-500"
                placeholder="e.g. 20"
              />
            </div>

            {marginPrice !== null && (
              <div className="mt-4 p-3 bg-emerald-50 border border-emerald-100 rounded-md">
                <div className="flex justify-between text-xs text-slate-600 dark:text-slate-400 mb-1">
                  <span>Profit Amount:</span>
                  <span className="font-mono text-emerald-600">₹{marginProfit?.toFixed(2)}</span>
                </div>
                <div className="flex justify-between text-sm font-semibold text-slate-900 dark:text-white border-t border-emerald-200 pt-1 mt-1">
                  <span>Selling Price:</span>
                  <span className="font-mono">₹{marginPrice?.toFixed(2)}</span>
                </div>
              </div>
            )}
          </div>
        )}

        {/* DISCOUNT CALCULATOR */}
        {activeTab === 'discount' && (
          <div className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">Original Amount</label>
              <input
                type="number"
                value={discAmount}
                onChange={(e) => setDiscAmount(e.target.value)}
                onKeyUp={calculateDiscount}
                onBlur={calculateDiscount}
                className="w-full border border-slate-300 rounded p-2 text-sm focus:ring-blue-500 focus:border-blue-500"
                placeholder="e.g. 5000"
              />
            </div>
            
            <div className="flex items-end space-x-2">
              <div className="flex-1">
                <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">Discount Value</label>
                <input
                  type="number"
                  value={discValue}
                  onChange={(e) => setDiscValue(e.target.value)}
                  onKeyUp={calculateDiscount}
                  onBlur={calculateDiscount}
                  className="w-full border border-slate-300 rounded p-2 text-sm focus:ring-blue-500 focus:border-blue-500"
                  placeholder="e.g. 10"
                />
              </div>
              <div className="w-24">
                <select
                  value={discType}
                  onChange={(e) => { setDiscType(e.target.value as any); setTimeout(calculateDiscount, 0); }}
                  className="w-full border border-slate-300 rounded p-2 text-sm focus:ring-blue-500 focus:border-blue-500"
                >
                  <option value="percent">%</option>
                  <option value="flat">Flat (₹)</option>
                </select>
              </div>
            </div>

            {discFinal !== null && (
              <div className="mt-4 p-3 bg-amber-50 border border-amber-100 rounded-md">
                <div className="flex justify-between text-xs text-slate-600 dark:text-slate-400 mb-1">
                  <span>Amount Saved:</span>
                  <span className="font-mono text-amber-600">
                    ₹{(parseFloat(discAmount) - discFinal).toFixed(2)}
                  </span>
                </div>
                <div className="flex justify-between text-sm font-semibold text-slate-900 dark:text-white border-t border-amber-200 pt-1 mt-1">
                  <span>Final Amount:</span>
                  <span className="font-mono">₹{discFinal?.toFixed(2)}</span>
                </div>
              </div>
            )}
          </div>
        )}
        
      </div>
    </div>
  );
}
