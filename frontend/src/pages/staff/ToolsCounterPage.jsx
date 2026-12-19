import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Hammer, Plus } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { checkinTool, checkoutTool } from '@/api/staff';
import { useApiQuery } from '@/hooks/useApiQuery';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { formatINR, formatISTDate } from '@/lib/format';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { FormDialog } from '@/components/shared/FormDialog';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

// Small Tools Counter screen: check-out (₹1,000 deposit), check-in, and API settlement display.
export function ToolsCounterPage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();

  const [checkoutOpen, setCheckoutOpen] = useState(false);
  const [machineId, setMachineId] = useState('');
  const [farmerId, setFarmerId] = useState('101');
  const [daysBooked, setDaysBooked] = useState('2');
  const [conditionOut, setConditionOut] = useState('Good working condition');

  const [checkinTarget, setCheckinTarget] = useState(null);
  const [conditionIn, setConditionIn] = useState('');
  const [damageFee, setDamageFee] = useState('0');
  const [lastSettlement, setLastSettlement] = useState(null);

  const { data, isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['tools'],
    path: API_PATHS.tools,
  });
  const { data: farmers = [] } = useApiQuery({ queryKey: ['farmers'], path: API_PATHS.farmers });

  const checkoutMutation = useMutation({
    mutationFn: checkoutTool,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tools'] });
      queryClient.invalidateQueries({ queryKey: ['machines'] });
      pushToast({ variant: 'success', title: t('staff.tools.checkedOut') });
      setCheckoutOpen(false);
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const checkinMutation = useMutation({
    mutationFn: ({ id, payload }) => checkinTool(id, payload),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['tools'] });
      queryClient.invalidateQueries({ queryKey: ['machines'] });
      queryClient.invalidateQueries({ queryKey: ['bills'] });
      setLastSettlement(res.settlement);
      pushToast({ variant: 'success', title: t('staff.tools.checkedIn') });
      setCheckinTarget(null);
      setConditionIn('');
      setDamageFee('0');
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  const tools = data?.tools || [];
  const rentals = data?.rentals || [];
  const availableTools = tools.filter((tool) => tool.status === 'available');

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            <Hammer className="h-6 w-6 text-emerald-600" />
            {t('staff.tools.title')}
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('staff.tools.subtitle')}</p>
        </div>
        <ActionGuard module="tools" action="create">
          <Button
            onClick={() => {
              setMachineId(String(availableTools[0]?.id || ''));
              setCheckoutOpen(true);
            }}
            disabled={availableTools.length === 0}
          >
            <Plus className="h-4 w-4" />
            {t('staff.tools.checkout')}
          </Button>
        </ActionGuard>
      </div>

      {/* API Settlement result banner after return */}
      {lastSettlement && (
        <Card className="border-emerald-300 bg-emerald-50/70 dark:border-emerald-800 dark:bg-emerald-950/40">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm text-emerald-900 dark:text-emerald-200">
              {t('staff.tools.settlementTitle')}
            </CardTitle>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-5">
            <div><p className="text-slate-500">Rent</p><p className="font-bold">{formatINR(lastSettlement.rent)}</p></div>
            <div><p className="text-slate-500">Late Fee</p><p className="font-bold text-red-700">{formatINR(lastSettlement.late_fee)}</p></div>
            <div><p className="text-slate-500">Damage</p><p className="font-bold text-red-700">{formatINR(lastSettlement.damage_fee)}</p></div>
            <div><p className="text-slate-500">{t('staff.tools.refund')}</p><p className="font-bold text-emerald-700">{formatINR(lastSettlement.refund)}</p></div>
            <div><p className="text-slate-500">{t('staff.tools.extraKhata')}</p><p className="font-bold text-red-700">{formatINR(lastSettlement.extra_to_khata)}</p></div>
          </CardContent>
        </Card>
      )}

      {/* Rentals list */}
      <div className="space-y-3">
        {rentals.map((r) => (
          <Card key={r.id}>
            <CardContent className="flex flex-col justify-between gap-3 p-4 sm:flex-row sm:items-center">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono font-bold text-slate-900 dark:text-slate-100">{r.tool_code}</span>
                  <span className="text-sm font-medium">{r.tool_name}</span>
                  <StatusBadge status={r.status} />
                  {r.late_days > 0 && r.status === 'open' && (
                    <Badge variant="red">{t('staff.tools.lateDays')}: {r.late_days}</Badge>
                  )}
                </div>
                <p className="text-sm text-slate-700 dark:text-slate-300">
                  {r.farmer_name} (+91 {r.farmer_phone}) • {t('staff.tools.deposit')}: {formatINR(r.deposit)}
                </p>
                <p className="text-xs text-slate-500">
                  Out: {formatISTDate(r.out_at, lang)} • Due: {formatISTDate(r.due_at, lang)} • {r.condition_out}
                </p>
              </div>

              {r.status === 'open' ? (
                <ActionGuard module="tools" action="update">
                  <Button size="sm" onClick={() => setCheckinTarget(r)}>
                    {t('staff.tools.checkin')}
                  </Button>
                </ActionGuard>
              ) : (
                <div className="text-right text-xs text-slate-500">
                  <p>{t('staff.tools.refund')}: <strong>{formatINR(r.refund)}</strong></p>
                  {r.condition_in && <p>{r.condition_in}</p>}
                </div>
              )}
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Checkout Dialog */}
      <FormDialog
        open={checkoutOpen}
        title={t('staff.tools.checkout')}
        onClose={() => setCheckoutOpen(false)}
        submitting={checkoutMutation.isPending}
        onSubmit={() =>
          checkoutMutation.mutate({
            machine_id: Number(machineId),
            farmer_id: Number(farmerId),
            days_booked: Number(daysBooked),
            condition_out: conditionOut,
          })
        }
      >
        <div>
          <label className="mb-1 block text-xs font-medium">{t('staff.tools.tool')}</label>
          <select
            value={machineId}
            onChange={(e) => setMachineId(e.target.value)}
            className="focus-ring h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
          >
            {availableTools.map((tool) => (
              <option key={tool.id} value={tool.id}>
                {tool.code} — {tool.type_name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium">{t('staff.tools.farmer')}</label>
          <select
            value={farmerId}
            onChange={(e) => setFarmerId(e.target.value)}
            className="focus-ring h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
          >
            {farmers.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name} (+91 {f.phone})
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium">{t('staff.tools.daysBooked')}</label>
          <Input type="number" min="1" value={daysBooked} onChange={(e) => setDaysBooked(e.target.value)} required />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium">{t('staff.tools.conditionOut')}</label>
          <Input value={conditionOut} onChange={(e) => setConditionOut(e.target.value)} required />
        </div>
      </FormDialog>

      {/* Checkin Dialog */}
      <FormDialog
        open={Boolean(checkinTarget)}
        title={`${t('staff.tools.checkin')} — ${checkinTarget?.tool_code}`}
        onClose={() => setCheckinTarget(null)}
        submitting={checkinMutation.isPending}
        onSubmit={() =>
          checkinMutation.mutate({
            id: checkinTarget.id,
            payload: { condition_in: conditionIn, damage_fee: Number(damageFee || 0) },
          })
        }
      >
        <p className="text-xs text-slate-500">
          {checkinTarget?.farmer_name} • {t('staff.tools.lateDays')}: <strong>{checkinTarget?.late_days || 0}</strong> • Deposit: {formatINR(checkinTarget?.deposit || 1000)}
        </p>
        <div>
          <label className="mb-1 block text-xs font-medium">{t('staff.tools.conditionIn')}</label>
          <Input value={conditionIn} onChange={(e) => setConditionIn(e.target.value)} placeholder="e.g. Cracked nozzle" required />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium">{t('staff.tools.damageFee')}</label>
          <Input type="number" min="0" value={damageFee} onChange={(e) => setDamageFee(e.target.value)} />
        </div>
      </FormDialog>
    </div>
  );
}
