

interface Column {
  key: string;
  header: string;
  align?: 'left' | 'right' | 'center';
  formatter?: (val: any) => string;
}

interface ReportTableProps {
  columns: Column[];
  data: any[];
  isLoading: boolean;
}

export function ReportTable({ columns, data, isLoading }: ReportTableProps) {
  if (isLoading) {
    return (
      <div className="w-full flex items-center justify-center p-12">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  if (data.length === 0) {
    return (
      <div className="w-full flex items-center justify-center p-12 text-gray-500 dark:text-gray-400 dark:text-gray-500 bg-gray-50 dark:bg-slate-800/50 rounded-lg border border-gray-200 dark:border-slate-800">
        No data available for the selected period.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200 dark:border-slate-800 bg-white dark:bg-[#111827]">
      <table className="w-full text-sm text-left whitespace-nowrap">
        <thead className="text-xs text-gray-700 dark:text-gray-300 uppercase bg-gray-50 dark:bg-slate-800/50 border-b border-gray-200 dark:border-slate-800">
          <tr>
            {columns.map((col) => (
              <th 
                key={col.key} 
                className={`px-6 py-3 font-semibold ${col.align === 'right' ? 'text-right' : col.align === 'center' ? 'text-center' : 'text-left'}`}
              >
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.map((row, idx) => (
            <tr key={idx} className="bg-white dark:bg-[#111827] border-b border-gray-100 hover:bg-gray-50 dark:bg-slate-800/50 last:border-0">
              {columns.map((col) => (
                <td 
                  key={col.key} 
                  className={`px-6 py-4 ${col.align === 'right' ? 'text-right' : col.align === 'center' ? 'text-center' : 'text-left'}`}
                >
                  {col.formatter ? col.formatter(row[col.key]) : (row[col.key] ?? '-')}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
