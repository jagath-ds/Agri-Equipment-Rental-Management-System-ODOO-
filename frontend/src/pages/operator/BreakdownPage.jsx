import { useEffect, useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, Wrench } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { reportBreakdown } from '@/api/operator';
import { completeRepair } from '@/api/staff';
import { useApiQuery } from '@/hooks/useApiQuery';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { formatINR, formatIST } from '@/lib/format';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

// Shared Repairs / Operator Breakdown screen (marks machine in_repair and lets Staff/Owner mark done).
export function BreakdownPage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();

  const [machineId, setMachineId] = useState('');
  const [issue, setIssue] = useState('');

  const { data: machines = [] } = useApiQuery({
    queryKey: ['machines-picker'],
    path: `${API_PATHS.machines}/picker`,
  });
  const { data: repairs = [], isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['repairs'],
    path: API_PATHS.repairs,
  });

  useEffect(() => {
    if (machines.length && !machineId) {
      setMachineId(String(machines[0].id));
    }
  }, [machines, machineId]);

  const breakdownMutation = useMutation({
    mutationFn: reportBreakdown,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['repairs'] });
      queryClient.invalidateQueries({ queryKey: ['machines'] });
      queryClient.invalidateQueries({ queryKey: ['machines-picker'] });
      setIssue('');
      pushToast({ variant: 'warning', title: t('operator.breakdown.savedToast') });
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const doneMutation = useMutation({
    mutationFn: (id) => completeRepair(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['repairs'] });
      queryClient.invalidateQueries({ queryKey: ['machines'] });
      pushToast({ variant: 'success', title: t('staff.machines.repairCompleted') });
    },
  });

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
          <Wrench className="h-6 w-6 text-red-600" />
          {t('operator.breakdown.title')}
        </h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('operator.breakdown.subtitle')}</p>
      </div>

      <ActionGuard module="repairs" action="create">
        <Card className="border-red-200 dark:border-red-900">
          <CardContent className="p-5">
            <form
              className="space-y-4"
              onSubmit={(e) => {
                e.preventDefault();
                breakdownMutation.mutate({
                  machine_id: Number(machineId),
                  type: 'breakdown',
                  issue: issue.trim(),
                  cost: 0,
                });
              }}
            >
              <div>
                <label className="mb-1.5 block text-sm font-medium">{t('operator.breakdown.machine')}</label>
                <select
                  value={machineId}
                  onChange={(e) => setMachineId(e.target.value)}
                  className="focus-ring h-12 w-full rounded-xl border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
                >
                  {machines.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.code} — {lang === 'hi' ? m.type_name_hi : m.type_name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-1.5 block text-sm font-medium">{t('operator.breakdown.issue')}</label>
                <Input
                  className="h-12 text-base"
                  value={issue}
                  onChange={(e) => setIssue(e.target.value)}
                  placeholder={t('operator.breakdown.issuePlaceholder')}
                  required
                />
              </div>

              <Button
                type="submit"
                variant="danger"
                size="lg"
                className="h-14 w-full text-base font-bold"
                disabled={breakdownMutation.isPending}
              >
                <AlertTriangle className="h-5 w-5" />
                {t('operator.breakdown.submitBtn')}
              </Button>
            </form>
          </CardContent>
        </Card>
      </ActionGuard>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-base">{t('operator.breakdown.history')}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2.5">
          {repairs.map((r) => (
            <div
              key={r.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-100 px-3 py-3 text-sm dark:border-slate-800"
            >
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono font-bold">{r.machine_code}</span>
                  <StatusBadge status={r.status} />
                </div>
                <p className="mt-0.5 text-slate-700 dark:text-slate-300">{r.issue}</p>
                <p className="text-xs text-slate-500">
                  {r.reported_by} • {formatIST(r.created_at, lang)}
                  {r.cost > 0 ? ` • ${formatINR(r.cost)}` : ''}
                </p>
              </div>

              {r.status === 'open' && (
                <ActionGuard module="repairs" action="update">
                  <Button size="sm" disabled={doneMutation.isPending} onClick={() => doneMutation.mutate(r.id)}>
                    {t('staff.machines.repairDone')}
                  </Button>
                </ActionGuard>
              )}
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
