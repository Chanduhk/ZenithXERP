import { useState, useEffect } from 'react';
import { Monitor, Moon, Sun } from 'lucide-react';
type Theme = 'light' | 'dark' | 'system';

export default function AppearancePage() {
  const [theme, setTheme] = useState<Theme>('system');

  useEffect(() => {
    const savedTheme = localStorage.getItem('zenithx-theme') as Theme | null;
    if (savedTheme) {
      setTheme(savedTheme);
    }
  }, []);

  const handleThemeChange = (newTheme: Theme) => {
    setTheme(newTheme);
    localStorage.setItem('zenithx-theme', newTheme);
    
    // Apply theme
    const root = window.document.documentElement;
    root.classList.remove('light', 'dark');

    if (newTheme === 'system') {
      const systemTheme = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
      root.classList.add(systemTheme);
    } else {
      root.classList.add(newTheme);
    }
  };

  return (
    <div className="max-w-4xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Appearance</h1>
        <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500 mt-1">Customize how ZenithX ERP looks on your device.</p>
      </div>

      <div className="bg-white dark:bg-slate-900 shadow rounded-lg p-6">
        <h2 className="text-lg font-medium text-gray-900 dark:text-white mb-4 border-b dark:border-slate-800 pb-2">Theme Preferences</h2>
        
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-6">
          <button
            onClick={() => handleThemeChange('light')}
            className={`flex flex-col items-center p-6 border-2 rounded-xl transition-all ${
              theme === 'light' 
                ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20' 
                : 'border-gray-200 dark:border-slate-800 dark:border-slate-700 hover:border-gray-300 dark:border-slate-700 dark:hover:border-slate-600'
            }`}
          >
            <Sun className={`h-8 w-8 mb-3 ${theme === 'light' ? 'text-blue-500' : 'text-gray-500 dark:text-gray-400 dark:text-gray-500'}`} />
            <span className={`font-medium ${theme === 'light' ? 'text-blue-700 dark:text-blue-400' : 'text-gray-700 dark:text-gray-300'}`}>Light</span>
          </button>
          
          <button
            onClick={() => handleThemeChange('dark')}
            className={`flex flex-col items-center p-6 border-2 rounded-xl transition-all ${
              theme === 'dark' 
                ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20' 
                : 'border-gray-200 dark:border-slate-800 dark:border-slate-700 hover:border-gray-300 dark:border-slate-700 dark:hover:border-slate-600'
            }`}
          >
            <Moon className={`h-8 w-8 mb-3 ${theme === 'dark' ? 'text-blue-500' : 'text-gray-500 dark:text-gray-400 dark:text-gray-500'}`} />
            <span className={`font-medium ${theme === 'dark' ? 'text-blue-700 dark:text-blue-400' : 'text-gray-700 dark:text-gray-300'}`}>Dark</span>
          </button>

          <button
            onClick={() => handleThemeChange('system')}
            className={`flex flex-col items-center p-6 border-2 rounded-xl transition-all ${
              theme === 'system' 
                ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20' 
                : 'border-gray-200 dark:border-slate-800 dark:border-slate-700 hover:border-gray-300 dark:border-slate-700 dark:hover:border-slate-600'
            }`}
          >
            <Monitor className={`h-8 w-8 mb-3 ${theme === 'system' ? 'text-blue-500' : 'text-gray-500 dark:text-gray-400 dark:text-gray-500'}`} />
            <span className={`font-medium ${theme === 'system' ? 'text-blue-700 dark:text-blue-400' : 'text-gray-700 dark:text-gray-300'}`}>System Default</span>
          </button>
        </div>
        <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500 mt-6">
          Note: Dark mode applies to the application interface only. Printed invoices and quotations will always remain white for professional sharing.
        </p>
      </div>
    </div>
  );
}
