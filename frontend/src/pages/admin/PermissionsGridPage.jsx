import { useEffect, useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Loader2, Save, ShieldCheck } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { saveRolePermissions } from '@/api/admin';
import { useApiQuery } from '@/hooks/useApiQuery';
import { ME_QUERY_KEY } from '@/hooks/useMe';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';

const ROLE_ORDER = ['staff', 'farmer', 'operator', 'owner', 'admin'];
const ADMIN_LOCKED_MODULES = new Set(['permissions', 'users']);

// Live DB Roles & Permissions matrix editor (role x module C/R/U/D + all/own scope).
export function PermissionsGridPage() {
  const { t } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();

  const [activeRole, setActiveRole] = useState('staff');
  const [draftRows, setDraftRows] = useState([]);
  const [isDirty, setIsDirty] = useState(false);

  const { data, isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['permissions-matrix'],
    path: API_PATHS.permissions,
  });

  useEffect(() => {
    if (!isDirty && data?.roles?.[activeRole]) {
      setDraftRows(JSON.parse(JSON.stringify(data.roles[activeRole])));
    }
  }, [data, activeRole, isDirty]);

  const switchRole = (role) => {
    if (role === activeRole) return;
    if (isDirty && !window.confirm('Discard unsaved permission changes?')) return;
    setIsDirty(false);
    setActiveRole(role);
    if (data?.roles?.[role]) {
      setDraftRows(JSON.parse(JSON.stringify(data.roles[role])));
    }
  };

  const saveMutation = useMutation({
    mutationFn: () => saveRolePermissions(activeRole, draftRows),
    onSuccess: () => {
      setIsDirty(false);
      queryClient.invalidateQueries({ queryKey: ['permissions-matrix'] });
      queryClient.invalidateQueries({ queryKey: ME_QUERY_KEY });
      queryClient.invalidateQueries({ queryKey: ['audit-logs'] });
      pushToast({ variant: 'success', title: t('admin.permsSaved') });
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const toggleFlag = (moduleName, field) => {
    if (moduleName === 'logs' && field === 'can_delete') return;
    if (activeRole === 'admin' && ADMIN_LOCKED_MODULES.has(moduleName) && (field === 'can_read' || field === 'can_update')) {
      return;
    }
    setIsDirty(true);
    setDraftRows((prev) =>
      prev.map((row) => (row.module === moduleName ? { ...row, [field]: !row[field] } : row))
    );
  };

  const changeScope = (moduleName, scope) => {
    if (activeRole === 'admin' && ADMIN_LOCKED_MODULES.has(moduleName)) return;
    setIsDirty(true);
    setDraftRows((prev) =>
      prev.map((row) => (row.module === moduleName ? { ...row, scope } : row))
    );
  };

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            <ShieldCheck className="h-6 w-6 text-emerald-600" />
            {t('admin.permsTitle')}
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('admin.permsSubtitle')}</p>
        </div>

        <ActionGuard module="permissions" action="update" requireAllScope>
          <Button disabled={saveMutation.isPending} onClick={() => saveMutation.mutate()}>
            {saveMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            {t('admin.savePerms')}
          </Button>
        </ActionGuard>
      </div>

      {/* Role selector tabs */}
      <div className="flex flex-wrap gap-2">
        {ROLE_ORDER.map((rn) => (
          <button
            key={rn}
            type="button"
            onClick={() => switchRole(rn)}
            className={`cursor-pointer rounded-full px-4 py-1.5 text-sm font-semibold capitalize transition ${
              activeRole === rn
                ? 'bg-emerald-600 text-white'
                : 'bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50 dark:bg-slate-900 dark:text-slate-300 dark:ring-slate-700'
            }`}
          >
            {rn}
          </button>
        ))}
      </div>

      <Card>
        <CardContent className="overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold text-slate-500 uppercase dark:border-slate-800 dark:bg-slate-800/60">
              <tr>
                <th className="px-4 py-3">Module</th>
                <th className="px-4 py-3 text-center">Create</th>
                <th className="px-4 py-3 text-center">Read</th>
                <th className="px-4 py-3 text-center">Update</th>
                <th className="px-4 py-3 text-center">Delete</th>
                <th className="px-4 py-3">Scope</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {draftRows.map((row) => {
                const locked = activeRole === 'admin' && ADMIN_LOCKED_MODULES.has(row.module);
                return (
                  <tr key={row.module} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/30">
                    <td className="px-4 py-2.5 font-mono text-xs font-semibold text-slate-900 dark:text-slate-100">
                      {row.module}
                    </td>
                    {['can_create', 'can_read', 'can_update', 'can_delete'].map((field) => {
                      const flagLocked =
                        (locked && (field === 'can_read' || field === 'can_update')) ||
                        (row.module === 'logs' && field === 'can_delete');
                      return (
                        <td key={field} className="px-4 py-2.5 text-center">
                          <input
                            type="checkbox"
                            checked={Boolean(row[field])}
                            disabled={flagLocked}
                            onChange={() => toggleFlag(row.module, field)}
                            className="h-4 w-4 cursor-pointer accent-emerald-600 disabled:opacity-50"
                          />
                        </td>
                      );
                    })}
                    <td className="px-4 py-2.5">
                      <select
                        value={row.scope}
                        disabled={locked}
                        onChange={(e) => changeScope(row.module, e.target.value)}
                        className="focus-ring h-8 rounded-lg border border-slate-300 bg-white px-2 text-xs dark:border-slate-700 dark:bg-slate-900"
                      >
                        <option value="all">all</option>
                        <option value="own">own</option>
                      </select>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  );
}
