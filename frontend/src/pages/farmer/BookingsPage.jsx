import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, CalendarClock, Plus, Tractor, User, XCircle } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { cancelBooking, rescheduleBooking } from '@/api/farmer';
import { useApiQuery } from '@/hooks/useApiQuery';
import { usePermissions } from '@/hooks/usePermissions';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { formatIST } from '@/lib/format';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { DataTable } from '@/components/shared/DataTable';
import { FormDialog } from '@/components/shared/FormDialog';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { ConflictBanner, NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Badge } from '@/components/ui/Badge';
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
  const [rescheduleDate, setRescheduleDate] = useState('2026-12-21');
  const [selectedSlot, setSelectedSlot] = useState(null);
  const [conflictError, setConflictError] = useState(null);
  const [cancelTarget, setCancelTarget] = useState(null);

  const { data: bookings = [], isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['bookings'],
    path: API_PATHS.bookings,
    refetchInterval: 8000,
  });

  const { data: slots = [], isLoading: slotsLoading } = useApiQuery({
    queryKey: ['reschedule-slots', rescheduleTarget?.machine_type_id, rescheduleTarget?.field_id, rescheduleDate],
    path: API_PATHS.slots,
    params: {
      machine_type_id: rescheduleTarget?.machine_type_id,
      field_id: rescheduleTarget?.field_id,
      date: rescheduleDate,
    },
    enabled: Boolean(rescheduleTarget && rescheduleDate),
  });

  const rescheduleMutation = useMutation({
    mutationFn: ({ id, payload }) => rescheduleBooking(id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['bookings'] });
      pushToast({ variant: 'success', title: t('bookings.rescheduledToast') });
      setRescheduleTarget(null);
      setSelectedSlot(null);
      setConflictError(null);
    },
    onError: (err) => {
      if (err.status === 409) setConflictError(err);
      else if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const cancelMutation = useMutation({
    mutationFn: (id) => cancelBooking(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['bookings'] });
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
    setRescheduleDate('2026-12-21');
    setSelectedSlot(null);
    setConflictError(null);
  };

  const handleRescheduleSubmit = () => {
    if (!rescheduleTarget || !selectedSlot) return;
    rescheduleMutation.mutate({
      id: rescheduleTarget.id,
      payload: {
        start_at: selectedSlot.start_at,
        end_at: selectedSlot.end_at,
        simulate_conflict: Boolean(selectedSlot.simulate_conflict),
      },
    });
  };

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  const tableColumns = [
    { key: 'queue_no', header: '#', render: (r) => `#${r.queue_no}` },
    { key: 'farmer_name', header: lang === 'hi' ? 'किसान' : 'Farmer' },
    { key: 'village_name', header: lang === 'hi' ? 'गाँव' : 'Village', render: (r) => (lang === 'hi' ? r.village_name_hi : r.village_name) },
    {
      key: 'machine_code',
      header: lang === 'hi' ? 'मशीन' : 'Machine',
      render: (r) => `${r.machine_code}${r.tractor_code ? ` + ${r.tractor_code}` : ''}`,
    },
    { key: 'crop', header: lang === 'hi' ? 'फसल' : 'Crop' },
    { key: 'start_at', header: 'IST', render: (r) => formatIST(r.start_at, lang) },
    { key: 'job_code', header: t('bookings.jobCode'), render: (r) => <span className="font-mono font-semibold">{r.job_code}</span> },
    { key: 'status', header: lang === 'hi' ? 'स्थिति' : 'Status', render: (r) => <StatusBadge status={r.status} /> },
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
                <ActionGuard module="bookings" action="update">
                  <Button variant="outline" size="sm" onClick={() => openReschedule(row)}>
                    {t('bookings.reschedule')}
                  </Button>
                </ActionGuard>
                <ActionGuard module="bookings" action="delete">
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
                          {lang === 'hi' ? b.machine_type_name_hi : b.machine_type_name}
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
                          {b.job_code}
                        </p>
                      </div>
                    </div>

                    <div className="space-y-1.5 text-sm text-slate-700 dark:text-slate-300">
                      <p className="flex items-center gap-2">
                        <CalendarClock className="h-4 w-4 shrink-0 text-emerald-600" />
                        <span>{formatIST(b.start_at, lang)}</span>
                      </p>
                      <p className="flex items-center gap-2">
                        <User className="h-4 w-4 shrink-0 text-slate-400" />
                        <span>
                          {t('bookings.operator')}: {lang === 'hi' ? b.operator_name_hi : b.operator_name}
                        </span>
                      </p>
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        {t('bookings.field')}: {b.field_name} ({b.acres} {t('bookings.acres')}) •{' '}
                        {lang === 'hi' ? b.village_name_hi : b.village_name}
                      </p>
                    </div>

                    {b.status === 'booked' && (
                      <p className="text-[11px] text-slate-500 dark:text-slate-400">{t('bookings.jobCodeHint')}</p>
                    )}

                    {b.status === 'booked' && (
                      <div className="flex flex-wrap gap-2 border-t border-slate-100 pt-3 dark:border-slate-800">
                        <ActionGuard module="bookings" action="update">
                          <Button variant="outline" size="md" className="flex-1" onClick={() => openReschedule(b)}>
                            {t('bookings.reschedule')}
                          </Button>
                        </ActionGuard>
                        <ActionGuard module="bookings" action="delete">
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
        submitting={rescheduleMutation.isPending}
      >
        {conflictError && (
          <ConflictBanner
            error={conflictError}
            onDismiss={() => setConflictError(null)}
            onSelectSlot={(slot) => {
              setSelectedSlot({ ...slot, simulate_conflict: false });
              setConflictError(null);
            }}
          />
        )}

        <div>
          <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
            {t('book.date')}
          </label>
          <Input
            type="date"
            value={rescheduleDate}
            onChange={(e) => {
              setRescheduleDate(e.target.value);
              setSelectedSlot(null);
              setConflictError(null);
            }}
          />
        </div>

        <div className="space-y-2">
          <p className="text-sm font-medium text-slate-700 dark:text-slate-300">{t('book.freeSlots')}</p>
          {slotsLoading ? (
            <p className="text-xs text-slate-500">{t('book.loadingSlots')}</p>
          ) : (
            slots.map((slot) => (
              <button
                key={slot.slot_id}
                type="button"
                onClick={() => {
                  setSelectedSlot(slot);
                  setConflictError(null);
                }}
                className={`flex w-full cursor-pointer items-center justify-between rounded-xl border p-3 text-left text-xs transition ${
                  selectedSlot?.slot_id === slot.slot_id
                    ? 'border-emerald-600 bg-emerald-50 dark:bg-emerald-950/60'
                    : 'border-slate-200 dark:border-slate-700'
                }`}
              >
                <span className="font-semibold text-slate-900 dark:text-slate-100">
                  {formatIST(slot.start_at, lang)} — {slot.machine_code}
                </span>
                {slot.simulate_conflict && <Badge variant="amber">409 demo</Badge>}
              </button>
            ))
          )}
        </div>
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
