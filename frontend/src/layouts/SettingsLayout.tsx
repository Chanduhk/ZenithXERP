
import { NavLink, Outlet } from 'react-router-dom';
import { Building, Palette, User, Info, Plug, DatabaseBackup } from 'lucide-react';

export default function SettingsLayout() {
  const navItems = [
    { name: 'Company Setup', path: '/app/settings/company', icon: <Building size={18} />, description: 'Business details' },
    { name: 'Integrations', path: '/app/settings/integrations', icon: <Plug size={18} />, description: 'Connect external apps' },
    { name: 'Backup & Restore', path: '/app/settings/backups', icon: <DatabaseBackup size={18} />, description: 'Manage databases' },
    { name: 'Appearance', path: '/app/settings/appearance', icon: <Palette size={18} />, description: 'Theme preferences' },
    { name: 'User Profile', path: '/app/settings/profile', icon: <User size={18} />, description: 'Account settings' },
    { name: 'About', path: '/app/settings/about', icon: <Info size={18} />, description: 'Application info' },
  ];

  return (
    <div className="flex flex-col h-full">
      <div className="mb-6 hidden">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Settings</h1>
        <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-500 mt-1">Manage your application and account preferences.</p>
      </div>

      <div className="flex flex-col md:flex-row gap-8 flex-1 min-h-0">
        {/* Secondary Sidebar */}
        <aside className="w-full md:w-64 flex-shrink-0">
          <div className="mb-4">
            <h2 className="text-lg font-semibold text-slate-800 dark:text-slate-200">Settings</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">Manage application preferences</p>
          </div>
          <nav className="space-y-2">
            {navItems.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) =>
                  `flex items-start p-3 rounded-lg transition-colors ${
                    isActive 
                      ? 'bg-blue-50 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400 border border-blue-100 dark:border-blue-800' 
                      : 'hover:bg-gray-100 dark:hover:bg-gray-800 text-gray-700 dark:text-gray-300 border border-transparent'
                  }`
                }
              >
                <div className="flex-shrink-0 mt-0.5">{item.icon}</div>
                <div className="ml-3">
                  <div className="text-sm font-medium">{item.name}</div>
                  <div className="text-xs opacity-80">{item.description}</div>
                </div>
              </NavLink>
            ))}
          </nav>
        </aside>

        {/* Content Area */}
        <main className="flex-1 overflow-y-auto pb-12 pr-2">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
