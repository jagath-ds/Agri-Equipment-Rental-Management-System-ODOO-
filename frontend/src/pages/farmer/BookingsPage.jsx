import { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, CalendarClock, Plus, Tractor, User, XCircle } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { cancelBooking, moveBooking, rescheduleBooking } from '@/api/farmer';
import { useApiQuery } from '@/hooks/useApiQuery';
import { usePermissions } from '@/hooks/usePermissions';
import { useTimeCheck } from '@/hooks/useTimeCheck';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { machineName, villageName } from '@/lib/names';
import { formatIST, formatISTDate, formatISTTime, istDay } from '@/lib/format';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { DataTable } from '@/components/shared/DataTable';
import { FormDialog } from '@/components/shared/FormDialog';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { TimeChooser } from '@/components/shared/TimeChooser';
import { ConflictBanner, NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

const STATUS_TABS = ['all', 'booked', 'in_progress', 'done', 'cancelled'];

// Shared Bookings page: renders mobile-first cards for "own" scope and dense DataTable for "all" scope.
export function BookingsPage() {
  const { t, lang } = useI18n();
  const navigate = useNavigate();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();
  const { isAllScope } = usePermissions();
  const allScope = isAllScope('bookings');

  const [tab, setTab] = useState('all');
  const [rescheduleTarget, setRescheduleTarget] = useState(null);
  const [when, setWhen] = useState({ date: '', start: '', end: '' });
  const [searchParams, setSearchParams] = useSearchParams();
  const askedFor = Number(searchParams.get('reschedule'));
  const [conflictError, setConflictError] = useState(null);
  const [cancelTarget, setCancelTarget] = useState(null);

  const { data: bookings = [], isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['bookings'],
    path: API_PATHS.bookings,
    refetchInterval: 8000,
  });

  const time = useTimeCheck({
    machineTypeId: rescheduleTarget?.machine_type_id,
    fieldId: rescheduleTarget?.field_id,
    bookingId: rescheduleTarget?.id,
    value: when,
  });

  const rescheduleMutation = useMutation({
    mutationFn: ({ id, payload }) => rescheduleBooking(id, payload),
    onSuccess: () => {
      ['bookings', 'booking', 'operator-jobs', 'availability', 'callbacks', 'rain-status', 'notifications'].forEach((key) =>
        queryClient.invalidateQueries({ queryKey: [key] })
      );
      pushToast({ variant: 'success', title: t('bookings.rescheduledToast') });
      setRescheduleTarget(null);
      setConflictError(null);
    },
    onError: (err) => {
      if (err.status === 409) setConflictError(err);
      else if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const moveMutation = useMutation({
    mutationFn: moveBooking,
    onSuccess: (booking) => {
      ['bookings', 'booking', 'operator-jobs', 'availability', 'notifications'].forEach((key) =>
        queryClient.invalidateQueries({ queryKey: [key] })
      );
      const machines = [booking.machine_code, booking.tractor_code].filter(Boolean).join(' + ');
      pushToast({
        variant: 'success',
        title: t('bookings.movedToast', {
          machines,
          operator: (lang === 'hi' && booking.operator_name_hi) || booking.operator_name,
        }),
      });
    },
    onError: (err) => {
      if (err.status === 409) pushToast({ variant: 'error', title: t('bookings.moveFailed'), duration: 8000 });
      else if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const cancelMutation = useMutation({
    mutationFn: (id) => cancelBooking(id),
    onSuccess: () => {
      ['bookings', 'booking', 'operator-jobs', 'availability', 'notifications', 'callbacks'].forEach((key) =>
        queryClient.invalidateQueries({ queryKey: [key] })
      );
      pushToast({ variant: 'success', title: t('bookings.cancelledToast') });
      setCancelTarget(null);
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const filtered = tab === 'all' ? bookings : bookings.filter((b) => b.status === tab);

  const openReschedule = (booking) => {
    setRescheduleTarget(booking);
    const day = booking.start_at.slice(0, 10);
    setWhen({
      date: day < istDay() ? istDay() : day,
      start: booking.start_at.slice(11, 16),
      end: booking.end_at.slice(11, 16),
    });
    setConflictError(null);
  };

  const changeTime = (next) => {
    setWhen(next);
    setConflictError(null);
  };

  useEffect(() => {
    if (!askedFor || isLoading) return;
    const booking = bookings.find((b) => b.id === askedFor && b.status === 'booked');
    if (booking) openReschedule(booking);
    setSearchParams({}, { replace: true });
  }, [askedFor, isLoading, bookings, setSearchParams]);

  const handleRescheduleSubmit = () => {
    if (!rescheduleTarget || !time.isFree) return;
    rescheduleMutation.mutate({
      id: rescheduleTarget.id,
      payload: {
        start_at: time.startAt,
        end_at: time.endAt,
      },
    });
  };

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  const tableColumns = [
    { key: 'queue_no', header: '#', render: (r) => `#${r.queue_no}` },
    {
      key: 'farmer_name',
      header: lang === 'hi' ? 'किसान' : 'Farmer',
      render: (r) => (
        <div>
          <p>{(lang === 'hi' && r.farmer_name_hi) || r.farmer_name}</p>
          <p className="text-xs text-slate-500">{villageName(r.village_name, lang)}</p>
        </div>
      ),
    },
    {
      key: 'machine_code',
      header: lang === 'hi' ? 'मशीन' : 'Machine',
      render: (r) => (
        <div>
          <p>{`${r.machine_code}${r.tractor_code ? ` + ${r.tractor_code}` : ''}`}</p>
          <p className="text-xs text-slate-500">{r.crop}</p>
          {r.needs_move && (
            <p className="max-w-36 text-xs font-semibold whitespace-normal text-red-700 dark:text-red-400">
              {t('bookings.needsMove')}
            </p>
          )}
        </div>
      ),
    },
    {
      key: 'start_at',
      header: t('bookings.when'),
      render: (r) => (
        <div className="whitespace-nowrap">
          <p>{formatISTDate(r.start_at, lang)}</p>
          <p className="text-xs text-slate-500">
            {formatISTTime(r.start_at, lang)} – {formatISTTime(r.end_at, lang)}
          </p>
        </div>
      ),
    },
    {
      key: 'status',
      header: lang === 'hi' ? 'स्थिति' : 'Status',
      render: (r) => (
        <div>
          <StatusBadge status={r.status} />
          <p className="mt-1 text-xs whitespace-nowrap text-slate-500">
            {t('bookings.jobCode')}: <span className="font-mono font-semibold">{r.job_code}</span>
          </p>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            {allScope ? t('bookings.staffTitle') : t('bookings.title')}
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            {allScope ? t('bookings.staffSubtitle') : t('bookings.subtitle')}
          </p>
        </div>

        <ActionGuard module="bookings" action="create">
          <Link to="/bookings/new">
            <Button size="lg">
              <Plus className="h-5 w-5" />
              {t('bookings.bookNew')}
            </Button>
          </Link>
        </ActionGuard>
      </div>

      {/* All-scope table view for Staff/Owner/Admin */}
      {allScope ? (
        <DataTable
          columns={tableColumns}
          rows={bookings}
          searchableKeys={['farmer_name', 'village_name', 'machine_code', 'crop', 'job_code']}
          filterField="status"
          filterOptions={['booked', 'in_progress', 'done', 'cancelled'].map((s) => ({
            value: s,
            label: t(`status.${s}`),
          }))}
          onRowClick={(row) => navigate(`/bookings/${row.id}`)}
          renderActions={(row) =>
            row.status === 'booked' ? (
              <>
                {row.needs_move && (
                  <ActionGuard module="bookings" action="update">
                    <Button size="sm" disabled={moveMutation.isPending} onClick={() => moveMutation.mutate(row.id)}>
                      {t('bookings.move')}
                    </Button>
                  </ActionGuard>
                )}
                <ActionGuard module="bookings" action="update">
                  <Button variant="outline" size="sm" onClick={() => openReschedule(row)}>
                    {t('bookings.reschedule')}
                  </Button>
                </ActionGuard>
                <ActionGuard module="bookings" action="update">
                  <Button variant="ghost" size="sm" className="text-red-600" onClick={() => setCancelTarget(row)}>
                    {t('bookings.cancel')}
                  </Button>
                </ActionGuard>
              </>
            ) : null
          }
        />
      ) : (
        /* Mobile-first card view for Farmer ("own" scope) */
        <>
          <div className="flex flex-wrap gap-2">
            {STATUS_TABS.map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => setTab(s)}
                className={`cursor-pointer rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                  tab === s
                    ? 'bg-emerald-600 text-white'
                    : 'bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50 dark:bg-slate-900 dark:text-slate-300 dark:ring-slate-700'
                }`}
              >
                {s === 'all' ? t('bookings.filterAll') : t(`status.${s}`)}
              </button>
            ))}
          </div>

          {filtered.length === 0 ? (
            <Card>
              <CardContent className="flex flex-col items-center justify-center py-12 text-center">
                <Tractor className="mb-3 h-10 w-10 text-emerald-600" />
                <p className="text-base font-semibold text-slate-900 dark:text-slate-100">{t('bookings.emptyTitle')}</p>
                <p className="mt-1 max-w-xs text-sm text-slate-500 dark:text-slate-400">{t('bookings.emptyDesc')}</p>
                <ActionGuard module="bookings" action="create">
                  <Link to="/bookings/new" className="mt-5">
                    <Button size="lg">
                      <Plus className="h-5 w-5" />
                      {t('bookings.bookNew')}
                    </Button>
                  </Link>
                </ActionGuard>
              </CardContent>
            </Card>
          ) : (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {filtered.map((b) => (
                <Card key={b.id} className="overflow-hidden">
                  <CardContent className="space-y-4 p-5">
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <Link
                          to={`/bookings/${b.id}`}
                          className="text-base font-bold text-slate-900 hover:text-emerald-700 dark:text-slate-100 dark:hover:text-emerald-400"
                        >
                          {machineName(b.machine_type_name, lang)}
                        </Link>
                        <p className="text-xs text-slate-500 dark:text-slate-400">
                          {b.machine_code}
                          {b.tractor_code ? ` + ${b.tractor_code}` : ''} • {b.crop}
                        </p>
                      </div>
                      <StatusBadge status={b.status} />
                    </div>

                    {b.delay_flag && (
                      <Link
                        to="/notifications"
                        className="flex items-center gap-2 rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-900 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-200"
                      >
                        <AlertTriangle className="h-4 w-4 shrink-0" />
                        {b.delay_flag === 'rain' ? t('bookings.delayRain') : t('bookings.delayRepair')}
                      </Link>
                    )}

                    {/* Highlighted queue number + 4-digit job code */}
                    <div className="grid grid-cols-2 gap-3 rounded-xl bg-slate-50 p-3 dark:bg-slate-800/60">
                      <div>
                        <p className="text-[11px] font-medium text-slate-500 uppercase dark:text-slate-400">
                          {t('bookings.queue')}
                        </p>
                        <p className="text-xl font-bold text-emerald-700 dark:text-emerald-400">#{b.queue_no}</p>
                      </div>
                      <div>
                        <p className="text-[11px] font-medium text-slate-500 uppercase dark:text-slate-400">
                          {t('bookings.jobCode')}
                        </p>
                        <p className="font-mono text-xl font-bold tracking-widest text-slate-900 dark:text-slate-100">
                          {b.job_code || '—'}
                        </p>
                      </div>
                    </div>

                    <div className="space-y-1.5 text-sm text-slate-700 dark:text-slate-300">
                      <p className="flex items-center gap-2">
                        <CalendarClock className="h-4 w-4 shrink-0 text-emerald-600" />
                        <span>{formatIST(b.start_at, lang)} – {formatISTTime(b.end_at, lang)}</span>
                      </p>
                      <p className="flex items-center gap-2">
                        <User className="h-4 w-4 shrink-0 text-slate-400" />
                        <span>
                          {t('bookings.operator')}: {(lang === 'hi' && b.operator_name_hi) || b.operator_name}
                        </span>
                      </p>
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        {t('bookings.field')}: {b.field_name} ({b.acres} {t('bookings.acres')}) •{' '}
                        {villageName(b.village_name, lang)}
                      </p>
                    </div>

                    {b.status === 'booked' && b.job_code && (
                      <p className="text-[11px] text-slate-500 dark:text-slate-400">{t('bookings.jobCodeHint')}</p>
                    )}

                    {b.status === 'booked' && (
                      <div className="flex flex-wrap gap-2 border-t border-slate-100 pt-3 dark:border-slate-800">
                        <ActionGuard module="bookings" action="update">
                          <Button variant="outline" size="md" className="flex-1" onClick={() => openReschedule(b)}>
                            {t('bookings.reschedule')}
                          </Button>
                        </ActionGuard>
                        <ActionGuard module="bookings" action="update">
                          <Button
                            variant="ghost"
                            size="md"
                            className="flex-1 text-red-600 hover:bg-red-50 dark:hover:bg-red-950/40"
                            onClick={() => setCancelTarget(b)}
                          >
                            <XCircle className="h-4 w-4" />
                            {t('bookings.cancel')}
                          </Button>
                        </ActionGuard>
                      </div>
                    )}
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </>
      )}

      {/* Reschedule dialog */}
      <FormDialog
        open={Boolean(rescheduleTarget)}
        title={t('bookings.rescheduleTitle', { id: rescheduleTarget?.id })}
        onClose={() => setRescheduleTarget(null)}
        onSubmit={handleRescheduleSubmit}
        submitLabel={t('bookings.reschedule')}
        submitDisabled={!time.isFree}
        submitting={rescheduleMutation.isPending}
      >
        {conflictError && (
          <ConflictBanner
            error={conflictError}
            onDismiss={() => setConflictError(null)}
            onSelectSlot={(slot) =>
              changeTime({
                date: slot.start_at.slice(0, 10),
                start: slot.start_at.slice(11, 16),
                end: slot.end_at.slice(11, 16),
              })
            }
          />
        )}

        <div>
          <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
            {t('book.date')}
          </label>
          <Input
            type="date"
            value={when.date}
            min={istDay()}
            onChange={(e) => changeTime({ ...when, date: e.target.value })}
          />
        </div>

        <TimeChooser value={when} onChange={changeTime} time={time} />
      </FormDialog>

      {/* Cancel confirm dialog */}
      <FormDialog
        open={Boolean(cancelTarget)}
        title={t('bookings.cancelTitle', { id: cancelTarget?.id })}
        description={t('bookings.cancelDesc')}
        onClose={() => setCancelTarget(null)}
        onSubmit={() => cancelMutation.mutate(cancelTarget.id)}
        submitLabel={t('bookings.confirmCancel')}
        submitting={cancelMutation.isPending}
      >
        <p className="text-sm text-slate-600 dark:text-slate-400">
          {cancelTarget?.machine_code} • {formatIST(cancelTarget?.start_at, lang)}
        </p>
      </FormDialog>
    </div>
  );
}
