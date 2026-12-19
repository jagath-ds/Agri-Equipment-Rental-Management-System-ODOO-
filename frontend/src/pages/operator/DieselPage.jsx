import { useEffect, useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Fuel } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { createDieselEntry } from '@/api/operator';
import { useApiQuery } from '@/hooks/useApiQuery';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { formatINR, formatIST } from '@/lib/format';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

// Mobile-first Add Diesel screen for logging fuel litres and cost against a machine.
export function DieselPage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();

  const [machineId, setMachineId] = useState('');
  const [litres, setLitres] = useState('');
  const [cost, setCost] = useState('');

  const { data: machines = [] } = useApiQuery({
    queryKey: ['machines-picker'],
    path: `${API_PATHS.machines}/picker`,
  });
  const { data: entries = [], isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['diesel'],
    path: API_PATHS.diesel,
  });

  useEffect(() => {
    if (machines.length && !machineId) {
      setMachineId(String(machines[0].id));
    }
  }, [machines, machineId]);

  const saveMutation = useMutation({
    mutationFn: createDieselEntry,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['diesel'] });
      setLitres('');
      setCost('');
      pushToast({ variant: 'success', title: t('operator.diesel.savedToast') });
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
          <Fuel className="h-6 w-6 text-emerald-600" />
          {t('operator.diesel.title')}
        </h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('operator.diesel.subtitle')}</p>
      </div>

      <ActionGuard module="diesel" action="create">
        <Card>
          <CardContent className="p-5">
            <form
              className="space-y-4"
              onSubmit={(e) => {
                e.preventDefault();
                saveMutation.mutate({
                  machine_id: Number(machineId),
                  litres: Number(litres),
                  cost: Number(cost),
                });
              }}
            >
              <div>
                <label className="mb-1.5 block text-sm font-medium">{t('operator.diesel.machine')}</label>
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

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1.5 block text-sm font-medium">{t('operator.diesel.litres')}</label>
                  <Input
                    className="h-12 text-base"
                    type="number"
                    step="0.1"
                    min="0.1"
                    value={litres}
                    onChange={(e) => setLitres(e.target.value)}
                    required
                  />
                </div>
                <div>
                  <label className="mb-1.5 block text-sm font-medium">{t('operator.diesel.cost')}</label>
                  <Input
                    className="h-12 text-base"
                    type="number"
                    min="1"
                    value={cost}
                    onChange={(e) => setCost(e.target.value)}
                    required
                  />
                </div>
              </div>

              <Button type="submit" size="lg" className="h-14 w-full text-base font-bold" disabled={saveMutation.isPending}>
                <Fuel className="h-5 w-5" />
                {t('operator.diesel.saveBtn')}
              </Button>
            </form>
          </CardContent>
        </Card>
      </ActionGuard>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-base">{t('operator.diesel.recent')}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {entries.length === 0 ? (
            <p className="text-sm text-slate-500">—</p>
          ) : (
            entries.map((d) => (
              <div
                key={d.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-100 px-3 py-2.5 text-sm dark:border-slate-800"
              >
                <div>
                  <span className="font-mono font-bold">{d.machine_code}</span> • {d.litres} L
                  <p className="text-xs text-slate-500">{formatIST(d.created_at, lang)}</p>
                </div>
                <span className="font-semibold text-emerald-700 dark:text-emerald-400">{formatINR(d.cost)}</span>
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </div>
  );
}
