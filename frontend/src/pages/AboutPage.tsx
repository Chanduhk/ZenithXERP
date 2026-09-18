

export default function AboutPage() {
  return (
    <div className="max-w-4xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">About</h1>
        <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500 mt-1">Application information and details.</p>
      </div>

      <div className="bg-white dark:bg-slate-900 shadow rounded-lg p-8 flex flex-col items-center justify-center text-center">
        <div className="h-20 w-20 bg-blue-600 rounded-2xl flex items-center justify-center mb-6 shadow-lg">
          <span className="text-3xl font-bold text-white">Z</span>
        </div>
        
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">ZenithX ERP</h2>
        <p className="text-gray-500 dark:text-gray-400 dark:text-gray-500 mb-8 max-w-md">
          Professional Business Management & ERP System
        </p>
        
        <div className="w-full max-w-sm border-t border-gray-200 dark:border-slate-800 pt-6 space-y-4">
          <div className="flex justify-between items-center">
            <span className="text-sm font-medium text-gray-500 dark:text-gray-400 dark:text-gray-500">Version</span>
            <span className="text-sm font-medium text-gray-900 dark:text-white">1.0.0</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-sm font-medium text-gray-500 dark:text-gray-400 dark:text-gray-500">Build</span>
            <span className="text-sm font-medium text-gray-900 dark:text-white">Production</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-sm font-medium text-gray-500 dark:text-gray-400 dark:text-gray-500">Environment</span>
            <span className="text-sm font-medium text-gray-900 dark:text-white">Cloud</span>
          </div>
        </div>
        
        <div className="mt-12 text-xs text-gray-400 dark:text-gray-500 dark:text-gray-400 dark:text-gray-500">
          &copy; {new Date().getFullYear()} ZenithX ERP. All rights reserved.
        </div>
      </div>
    </div>
  );
}
