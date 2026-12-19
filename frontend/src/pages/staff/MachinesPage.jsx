import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, CheckCircle2, Tractor, UserCog, Wrench } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { completeRepair, createRepair, toggleOperatorLeave, updateMachine } from '@/api/staff';
import { useApiQuery } from '@/hooks/useApiQuery';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { formatINR } from '@/lib/format';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { FormDialog } from '@/components/shared/FormDialog';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

// Machines & Operators screen: status board, service-due warnings, operator leave toggles, and repair logging.
export function MachinesPage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();

  const [repairTarget, setRepairTarget] = useState(null);
  const [issue, setIssue] = useState('');
  const [cost, setCost] = useState('');

  const { data: machines = [], isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['machines'],
    path: API_PATHS.machines,
  });
  const { data: operators = [] } = useApiQuery({
    queryKey: ['operators'],
    path: `${API_PATHS.users}/operators`,
  });
  const { data: repairs = [] } = useApiQuery({
    queryKey: ['repairs'],
    path: API_PATHS.repairs,
  });

  const serviceMutation = useMutation({
    mutationFn: (id) => updateMachine(id, { mark_serviced: true, status: 'available' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['machines'] });
      pushToast({ variant: 'success', title: t('staff.machines.servicedToast') });
    },
  });

  const leaveMutation = useMutation({
    mutationFn: ({ id, onLeave }) => toggleOperatorLeave(id, onLeave),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['operators'] }),
  });

  const repairMutation = useMutation({
    mutationFn: createRepair,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['machines'] });
      queryClient.invalidateQueries({ queryKey: ['repairs'] });
      pushToast({ variant: 'warning', title: t('staff.machines.repairLogged') });
      setRepairTarget(null);
      setIssue('');
      setCost('');
    },
  });

  const doneMutation = useMutation({
    mutationFn: (id) => completeRepair(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['machines'] });
      queryClient.invalidateQueries({ queryKey: ['repairs'] });
      pushToast({ variant: 'success', title: t('staff.machines.repairCompleted') });
    },
  });

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  const fleet = machines.filter((m) => !m.is_tool);
  const openRepairs = repairs.filter((r) => r.status === 'open');

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
          <Tractor className="h-6 w-6 text-emerald-600" />
          {t('staff.machines.title')}
        </h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('staff.machines.subtitle')}</p>
      </div>

      {/* Fleet cards */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {fleet.map((m) => (
          <Card key={m.id} className={m.service_warning ? 'border-amber-300 dark:border-amber-800' : ''}>
            <CardContent className="space-y-3 p-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="font-mono text-base font-bold text-slate-900 dark:text-slate-100">{m.code}</span>
                  <p className="text-xs text-slate-500">{lang === 'hi' ? m.type_name_hi : m.type_name}</p>
                </div>
                <StatusBadge status={m.status} />
              </div>

              <div className="flex items-center justify-between text-xs text-slate-600 dark:text-slate-400">
                <span>
                  {t('staff.machines.engineHours')}: <strong>{m.engine_hours}h</strong>
                </span>
                <span>
                  {t('staff.machines.serviceDue')}: <strong>{m.service_due_at_hours}h</strong>
                </span>
              </div>

              {m.service_warning && (
                <div className="flex items-center gap-1.5 rounded-lg bg-amber-50 px-2.5 py-1.5 text-xs font-medium text-amber-800 dark:bg-amber-950/60 dark:text-amber-300">
                  <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                  {t('staff.machines.serviceWarning')}
                </div>
              )}

              <div className="flex flex-wrap gap-2 border-t border-slate-100 pt-2.5 dark:border-slate-800">
                <ActionGuard module="repairs" action="create">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setRepairTarget(m)}
                  >
                    <Wrench className="h-3.5 w-3.5" />
                    {t('staff.machines.logRepair')}
                  </Button>
                </ActionGuard>
                {m.service_warning && (
                  <ActionGuard module="machines" action="update">
                    <Button
                      size="sm"
                      disabled={serviceMutation.isPending}
                      onClick={() => serviceMutation.mutate(m.id)}
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      {t('staff.machines.markServiced')}
                    </Button>
                  </ActionGuard>
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Open repairs */}
      {openRepairs.length > 0 && (
        <Card className="border-red-200 dark:border-red-900">
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-base text-red-700 dark:text-red-400">
              <Wrench className="h-5 w-5" />
              Open Repairs ({openRepairs.length})
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {openRepairs.map((r) => (
              <div
                key={r.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-red-100 bg-red-50/40 px-3 py-2.5 text-sm dark:border-red-900/50 dark:bg-red-950/30"
              >
                <div>
                  <span className="font-mono font-bold">{r.machine_code}</span> — {r.issue}{' '}
                  <span className="text-xs text-slate-500">({formatINR(r.cost)})</span>
                </div>
                <ActionGuard module="repairs" action="update">
                  <Button size="sm" disabled={doneMutation.isPending} onClick={() => doneMutation.mutate(r.id)}>
                    {t('staff.machines.repairDone')}
                  </Button>
                </ActionGuard>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {/* Operators Leave Status */}
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-base">
            <UserCog className="h-5 w-5 text-emerald-600" />
            {t('staff.machines.operatorsTitle')}
          </CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
          {operators.map((op) => (
            <div
              key={op.id}
              className="flex items-center justify-between gap-2 rounded-xl border border-slate-200 p-3 dark:border-slate-800"
            >
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-slate-900 dark:text-slate-100">
                  {lang === 'hi' ? op.name_hi || op.name : op.name}
                </p>
                <p className="text-xs text-slate-500">{op.village_name}</p>
              </div>
              <ActionGuard module="machines" action="update" fallback={
                <Badge variant={op.on_leave ? 'amber' : 'emerald'}>
                  {op.on_leave ? t('staff.machines.onLeave') : t('staff.machines.available')}
                </Badge>
              }>
                <Button
                  variant={op.on_leave ? 'warning' : 'outline'}
                  size="sm"
                  disabled={leaveMutation.isPending}
                  onClick={() => leaveMutation.mutate({ id: op.id, onLeave: !op.on_leave })}
                >
                  {op.on_leave ? t('staff.machines.onLeave') : t('staff.machines.available')}
                </Button>
              </ActionGuard>
            </div>
          ))}
        </CardContent>
      </Card>

      {/* Log Repair Dialog */}
      <FormDialog
        open={Boolean(repairTarget)}
        title={`${t('staff.machines.logRepair')} — ${repairTarget?.code}`}
        onClose={() => setRepairTarget(null)}
        submitLabel={t('staff.machines.logRepair')}
        submitting={repairMutation.isPending}
        onSubmit={() =>
          repairMutation.mutate({
            machine_id: repairTarget.id,
            type: 'breakdown',
            issue,
            cost: Number(cost || 0),
          })
        }
      >
        <div>
          <label className="mb-1 block text-xs font-medium">{t('staff.machines.repairIssue')}</label>
          <Input value={issue} onChange={(e) => setIssue(e.target.value)} required />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium">{t('staff.machines.repairCost')}</label>
          <Input type="number" min="0" value={cost} onChange={(e) => setCost(e.target.value)} />
        </div>
      </FormDialog>
    </div>
  );
}
