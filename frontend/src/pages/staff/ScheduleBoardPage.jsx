import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, CalendarRange, CloudRain, ListOrdered, Plus } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { sendRainAlert } from '@/api/staff';
import { useApiQuery } from '@/hooks/useApiQuery';
import { usePermissions } from '@/hooks/usePermissions';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { machineName, villageName } from '@/lib/names';
import { formatISTTime, istDay } from '@/lib/format';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { FormDialog } from '@/components/shared/FormDialog';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

// Schedule board: one row per machine with linked tractor badges, fair queue list, and Rain Alert sender.
export function ScheduleBoardPage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();
  const { can, isAllScope } = usePermissions();
  const canReadMachines = can('machines', 'read') && isAllScope('machines');
  const canReadRain = can('notifications', 'read') && isAllScope('notifications');

  const [date, setDate] = useState(istDay());
  const [rainDate, setRainDate] = useState(istDay());
  const [rainOpen, setRainOpen] = useState(false);
  const [selectedVillages, setSelectedVillages] = useState([]);

  const { data: machines = [], isLoading: mLoading, isError: mError, error: mErr, refetch: refetchM } = useApiQuery({
    queryKey: ['machines'],
    path: API_PATHS.machines,
    enabled: canReadMachines,
  });
  const { data: bookings = [], isLoading: bLoading, isError: bError, error: bErr, refetch: refetchB } = useApiQuery({
    queryKey: ['bookings'],
    path: API_PATHS.bookings,
    refetchInterval: 8000,
  });
  const { data: villages = [] } = useApiQuery({
    queryKey: ['villages'],
    path: API_PATHS.villages,
    staleTime: 5 * 60 * 1000,
  });
  const { data: replies = { pending: [], replied: [] } } = useApiQuery({
    queryKey: ['rain-status', date],
    path: API_PATHS.rainStatus,
    params: { date },
    enabled: Boolean(date) && canReadRain,
    refetchInterval: 8000,
  });

  const rainMutation = useMutation({
    mutationFn: sendRainAlert,
    onSuccess: (res) => {
      ['bookings', 'rain-status', 'notifications', 'sms-messages', 'audit-logs'].forEach((key) =>
        queryClient.invalidateQueries({ queryKey: [key] })
      );
      pushToast({ variant: 'success', title: t('staff.schedule.rainSentToast', { count: res.notified_count }) });
      setRainOpen(false);
      setSelectedVillages([]);
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const toggleVillage = (id) => {
    setSelectedVillages((prev) =>
      prev.includes(id) ? prev.filter((v) => v !== id) : [...prev, id]
    );
  };

  if (mLoading || bLoading) return <PageSkeleton />;
  if (mError) return <NetworkErrorState message={mErr?.message} onRetry={() => refetchM()} />;
  if (bError) return <NetworkErrorState message={bErr?.message} onRetry={() => refetchB()} />;

  const fleetMachines = machines.filter((m) => !m.is_tool);
  const dayBookings = bookings.filter((b) => b.status !== 'cancelled' && (!date || (b.start_at || '').startsWith(date)));
  const queueList = dayBookings
    .filter((b) => b.status === 'booked')
    .sort((a, b) => a.queue_no - b.queue_no);
  const rainAlerts = [...replies.pending, ...replies.replied];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            <CalendarRange className="h-6 w-6 text-emerald-600" />
            {t('staff.schedule.title')}
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('staff.schedule.subtitle')}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Input
            type="date"
            className="w-40"
            value={date}
            onChange={(e) => setDate(e.target.value)}
          />
          <ActionGuard module="notifications" action="create" requireAllScope>
            <Button
              variant="warning"
              onClick={() => {
                setRainDate(date || istDay());
                setSelectedVillages([]);
                setRainOpen(true);
              }}
            >
              <CloudRain className="h-4 w-4" />
              {t('staff.schedule.rainSend')}
            </Button>
          </ActionGuard>
          <ActionGuard module="bookings" action="create">
            <Link to="/bookings/new">
              <Button>
                <Plus className="h-4 w-4" />
                {t('bookings.bookNew')}
              </Button>
            </Link>
          </ActionGuard>
        </div>
      </div>

      {/* Machine-by-machine schedule rows */}
      <Card>
        <CardContent className="divide-y divide-slate-100 p-0 dark:divide-slate-800">
          {fleetMachines.map((m) => {
            const blocks = dayBookings.filter((b) => b.machine_code === m.code || b.tractor_code === m.code);
            return (
              <div key={m.id} className="flex flex-col gap-2 p-4 sm:flex-row sm:items-center">
                <div className="flex w-full shrink-0 items-center justify-between gap-2 sm:w-52 sm:flex-col sm:items-start">
                  <div>
                    <span className="font-mono text-sm font-bold text-slate-900 dark:text-slate-100">{m.code}</span>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      {machineName(m.type_name, lang)}
                    </p>
                  </div>
                  <StatusBadge status={m.status} />
                </div>

                <div className="flex flex-1 flex-wrap gap-2">
                  {blocks.length === 0 ? (
                    <span className="text-xs text-slate-400">{t('staff.schedule.noBookingsDay')}</span>
                  ) : (
                    blocks.map((b) => (
                      <Link
                        key={b.id}
                        to={`/bookings/${b.id}`}
                        className={`flex flex-col gap-0.5 rounded-xl border px-3 py-2 text-xs transition hover:shadow-sm ${
                          b.delay_flag || b.needs_move
                            ? 'border-amber-300 bg-amber-50 text-amber-950 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-100'
                            : b.status === 'in_progress'
                            ? 'border-emerald-400 bg-emerald-50 text-emerald-950 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-100'
                            : 'border-sky-200 bg-sky-50 text-sky-950 dark:border-sky-800 dark:bg-sky-950/50 dark:text-sky-100'
                        }`}
                      >
                        <div className="flex items-center gap-1.5 font-semibold">
                          <span>#{b.queue_no} {(lang === 'hi' && b.farmer_name_hi) || b.farmer_name}</span>
                          {(b.delay_flag || b.needs_move) && <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />}
                        </div>
                        <span className="opacity-80">
                          {formatISTTime(b.start_at, lang)} – {formatISTTime(b.end_at, lang)} • {b.machine_code}
                          {b.tractor_code ? ` + ${b.tractor_code}` : ''} • {villageName(b.village_name, lang)}
                        </span>
                      </Link>
                    ))
                  )}
                </div>
              </div>
            );
          })}
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Fair queue list */}
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-base">
              <ListOrdered className="h-5 w-5 text-emerald-600" />
              {t('staff.schedule.queueTitle')}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {queueList.length === 0 ? (
              <p className="text-sm text-slate-500">{t('staff.schedule.noBookingsDay')}</p>
            ) : (
              queueList.map((b) => (
                <div
                  key={b.id}
                  className="flex items-center justify-between gap-2 rounded-xl border border-slate-100 bg-slate-50/70 px-3 py-2.5 text-sm dark:border-slate-800 dark:bg-slate-800/40"
                >
                  <div className="min-w-0">
                    <p className="font-semibold text-slate-900 dark:text-slate-100">
                      #{b.queue_no} • {(lang === 'hi' && b.farmer_name_hi) || b.farmer_name}
                    </p>
                    <p className="text-xs text-slate-500">
                      {b.machine_code}{b.tractor_code ? ` + ${b.tractor_code}` : ''} • {formatISTTime(b.start_at, lang)} – {formatISTTime(b.end_at, lang)}
                    </p>
                  </div>
                  <StatusBadge status={b.status} />
                </div>
              ))
            )}
          </CardContent>
        </Card>

        {/* Rain & repair alert tracking */}
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-base">
              <CloudRain className="h-5 w-5 text-amber-500" />
              {t('staff.schedule.unrepliedTitle')}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {rainAlerts.length === 0 ? (
              <p className="text-sm text-slate-500">—</p>
            ) : (
              rainAlerts.map((n) => (
                <div
                  key={n.notification_id}
                  className="flex items-start justify-between gap-2 rounded-xl border border-slate-100 px-3 py-2.5 text-xs dark:border-slate-800"
                >
                  <p className="line-clamp-2 text-slate-700 dark:text-slate-300">
                    <strong>{n.farmer_name}</strong> • +91 {n.phone}
                    {n.booking_id != null ? ` • #${n.booking_id}` : ''}
                  </p>
                  {n.response ? (
                    <StatusBadge status={n.response} />
                  ) : (
                    <Badge variant="amber">{t('staff.schedule.waitingReply')}</Badge>
                  )}
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>

      {/* Rain alert dialog */}
      <FormDialog
        open={rainOpen}
        title={t('staff.schedule.rainTitle')}
        description={t('staff.schedule.rainDesc')}
        onClose={() => {
          setRainOpen(false);
          setSelectedVillages([]);
        }}
        submitLabel={t('staff.schedule.rainSend')}
        submitDisabled={selectedVillages.length === 0 || !rainDate}
        submitting={rainMutation.isPending}
        onSubmit={() => rainMutation.mutate({ date: rainDate, village_ids: selectedVillages })}
      >
        <div>
          <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
            {t('staff.schedule.date')}
          </label>
          <Input type="date" value={rainDate} onChange={(e) => setRainDate(e.target.value)} required />
        </div>
        <div>
          <p className="mb-2 text-sm font-medium text-slate-700 dark:text-slate-300">
            {t('staff.farmers.village')}
          </p>
          <div className="grid grid-cols-2 gap-2">
            {villages.map((v) => {
              const checked = selectedVillages.includes(v.id);
              return (
                <label
                  key={v.id}
                  className={`flex cursor-pointer items-center gap-2 rounded-lg border px-3 py-2 text-sm ${
                    checked
                      ? 'border-amber-500 bg-amber-50 dark:bg-amber-950/50'
                      : 'border-slate-200 dark:border-slate-700'
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggleVillage(v.id)}
                    className="accent-emerald-600"
                  />
                  <span>{villageName(v.name, lang)}</span>
                </label>
              );
            })}
          </div>
        </div>
      </FormDialog>
    </div>
  );
}
