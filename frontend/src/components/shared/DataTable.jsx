import { useMemo, useState } from 'react';
import { ChevronLeft, ChevronRight, Search, Sprout } from 'lucide-react';
import { useI18n } from '@/i18n';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Skeleton } from '@/components/ui/Skeleton';

// Reusable table with client-side search/filter/pagination, loading skeletons, and empty state.
export function DataTable({
  columns = [],
  rows = [],
  rowKey = 'id',
  loading = false,
  searchableKeys = [],
  filterField,
  filterOptions = [],
  pageSize = 8,
  emptyTitle,
  emptyDescription,
  toolbarExtra,
  renderActions,
  onRowClick,
}) {
  const { t } = useI18n();
  const [query, setQuery] = useState('');
  const [filterValue, setFilterValue] = useState('');
  const [page, setPage] = useState(1);

  const filteredRows = useMemo(() => {
    const q = query.trim().toLowerCase();
    return rows.filter((row) => {
      if (filterField && filterValue && String(row[filterField]) !== filterValue) return false;
      if (!q) return true;
      const keys = searchableKeys.length ? searchableKeys : columns.map((c) => c.key).filter(Boolean);
      return keys.some((k) => {
        const value = row[k] ?? '';
        const text = typeof value === 'object' ? JSON.stringify(value) : String(value);
        return text.toLowerCase().includes(q);
      });
    });
  }, [rows, query, filterValue, filterField, searchableKeys, columns]);

  const totalPages = Math.max(1, Math.ceil(filteredRows.length / pageSize));
  const safePage = Math.min(page, totalPages);
  const startIdx = (safePage - 1) * pageSize;
  const pagedRows = filteredRows.slice(startIdx, startIdx + pageSize);

  const handleSearch = (e) => {
    setQuery(e.target.value);
    setPage(1);
  };

  const handleFilter = (e) => {
    setFilterValue(e.target.value);
    setPage(1);
  };

  return (
    <div className="space-y-3">
      {(searchableKeys.length > 0 || filterOptions.length > 0 || toolbarExtra) && (
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-1 flex-wrap items-center gap-2 min-w-[200px]">
            <div className="relative flex-1 min-w-[180px] max-w-xs">
              <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <Input
                value={query}
                onChange={handleSearch}
                placeholder={t('table.search')}
                className="pl-9"
              />
            </div>

            {filterField && filterOptions.length > 0 && (
              <select
                value={filterValue}
                onChange={handleFilter}
                className="focus-ring h-10 rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-800 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
              >
                <option value="">{t('table.all')}</option>
                {filterOptions.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            )}
          </div>

          {toolbarExtra && <div className="flex items-center gap-2">{toolbarExtra}</div>}
        </div>
      )}

      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
        {loading ? (
          <div className="space-y-3 p-4">
            <Skeleton className="h-9 w-full" />
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
          </div>
        ) : pagedRows.length === 0 ? (
          <div className="flex flex-col items-center justify-center px-6 py-12 text-center">
            <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-400">
              <Sprout className="h-6 w-6" />
            </div>
            <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">
              {emptyTitle || t('table.emptyTitle')}
            </p>
            <p className="mt-1 max-w-xs text-xs text-slate-500 dark:text-slate-400">
              {emptyDescription || t('table.emptyDesc')}
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold tracking-wider text-slate-500 uppercase dark:border-slate-800 dark:bg-slate-800/60 dark:text-slate-400">
                <tr>
                  {columns.map((col) => (
                    <th key={col.key} className="px-4 py-3 whitespace-nowrap">
                      {col.header}
                    </th>
                  ))}
                  {renderActions && <th className="px-4 py-3 text-right whitespace-nowrap">{t('table.actions')}</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {pagedRows.map((row, idx) => (
                  <tr
                    key={row[rowKey] ?? idx}
                    onClick={onRowClick ? () => onRowClick(row) : undefined}
                    className={
                      onRowClick
                        ? 'cursor-pointer transition-colors hover:bg-emerald-50/50 dark:hover:bg-slate-800/50'
                        : 'hover:bg-slate-50/70 dark:hover:bg-slate-800/40'
                    }
                  >
                    {columns.map((col) => (
                      <td key={col.key} className="px-4 py-3 whitespace-nowrap text-slate-800 dark:text-slate-200">
                        {col.render ? col.render(row) : row[col.key] ?? '—'}
                      </td>
                    ))}
                    {renderActions && (
                      <td
                        className="px-4 py-3 text-right whitespace-nowrap"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <div className="inline-flex items-center gap-1">{renderActions(row)}</div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {!loading && filteredRows.length > pageSize && (
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500 dark:text-slate-400">
          <span>
            {t('table.showing', {
              from: startIdx + 1,
              to: Math.min(startIdx + pageSize, filteredRows.length),
              total: filteredRows.length,
            })}
          </span>
          <div className="flex items-center gap-2">
            <span>{t('table.page', { page: safePage, pages: totalPages })}</span>
            <Button
              variant="outline"
              size="sm"
              disabled={safePage <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              <ChevronLeft className="h-4 w-4" />
              {t('table.prev')}
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={safePage >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            >
              {t('table.next')}
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
