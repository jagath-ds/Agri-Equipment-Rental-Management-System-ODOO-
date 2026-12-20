import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { CalendarPlus, CheckCircle2, PhoneCall, PhoneMissed, PhoneOff } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { createCallback, updateCallbackAction } from '@/api/staff';
import { useApiQuery } from '@/hooks/useApiQuery';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { formatIST } from '@/lib/format';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { ShowMoreList } from '@/components/shared/ShowMoreList';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

// Staff Callbacks screen (v4 workflow): quick missed-call log, open list oldest first, 3 action buttons.
export function CallbacksPage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [tab, setTab] = useState('open');
  const [phone, setPhone] = useState('');
  const [note, setNote] = useState('');

  const { data: callbacks = [], isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['callbacks', tab],
    path: API_PATHS.callbacks,
    params: { status: tab },
    refetchInterval: 8000,
  });

  const createMutation = useMutation({
    mutationFn: createCallback,
    onSuccess: () => {
      ['callbacks', 'system-status', 'audit-logs'].forEach((key) =>
        queryClient.invalidateQueries({ queryKey: [key] })
      );
      setPhone('');
      setNote('');
      pushToast({ variant: 'success', title: t('staff.callbacks.loggedToast') });
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const actionMutation = useMutation({
    mutationFn: ({ id, action }) => updateCallbackAction(id, action),
    onSuccess: (_, vars) => {
      ['callbacks', 'system-status', 'audit-logs'].forEach((key) =>
        queryClient.invalidateQueries({ queryKey: [key] })
      );
      pushToast({
        variant: 'success',
        title: vars.action === 'no_booking' ? t('staff.callbacks.closedToast') : t('staff.callbacks.retryToast'),
      });
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const handleLog = (e) => {
    e.preventDefault();
    if (phone.length < 10) return;
    createMutation.mutate({ phone, note });
  };

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
          {t('staff.callbacks.title')}
        </h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('staff.callbacks.subtitle')}</p>
      </div>

      {/* Quick missed-call log form */}
      <ActionGuard module="callbacks" action="create">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-sm">
              <PhoneMissed className="h-4 w-4 text-red-600" />
              {t('staff.callbacks.logMissed')}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleLog} className="flex flex-col gap-2.5 sm:flex-row">
              <Input
                className="sm:w-52"
                type="tel"
                inputMode="numeric"
                maxLength={10}
                value={phone}
                onChange={(e) => setPhone(e.target.value.replace(/\D/g, ''))}
                placeholder={t('staff.callbacks.phonePlaceholder')}
                required
              />
              <Input
                className="flex-1"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder={t('staff.callbacks.notePlaceholder')}
              />
              <Button type="submit" disabled={createMutation.isPending || phone.length < 10}>
                <PhoneMissed className="h-4 w-4" />
                {t('staff.callbacks.logMissed')}
              </Button>
            </form>
          </CardContent>
        </Card>
      </ActionGuard>

      {/* Open / Closed tabs */}
      <div className="flex gap-2">
        {['open', 'done'].map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => setTab(s)}
            className={`cursor-pointer rounded-full px-4 py-1.5 text-xs font-semibold transition ${
              tab === s
                ? 'bg-emerald-600 text-white'
                : 'bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50 dark:bg-slate-900 dark:text-slate-300 dark:ring-slate-700'
            }`}
          >
            {s === 'open' ? t('staff.callbacks.openTab') : t('staff.callbacks.closedTab')}
          </button>
        ))}
      </div>

      {callbacks.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <PhoneCall className="mb-3 h-10 w-10 text-emerald-600" />
            <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">
              {tab === 'open' ? t('staff.callbacks.emptyOpen') : '—'}
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          <ShowMoreList items={callbacks}>{(cb) => (
            <Card key={cb.id}>
              <CardContent className="flex flex-col justify-between gap-4 p-4 sm:flex-row sm:items-center">
                <div className="min-w-0 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-base font-bold text-slate-900 dark:text-slate-100">
                      +91 {cb.phone}
                    </span>
                    {cb.farmer_name && <Badge variant="emerald">{(lang === 'hi' && cb.farmer_name_hi) || cb.farmer_name}</Badge>}
                    <Badge variant={cb.tries >= 2 ? 'amber' : 'outline'}>
                      {t('staff.callbacks.tries')}: {cb.tries}
                    </Badge>
                    <StatusBadge status={cb.status === 'done' ? 'closed' : cb.status} />
                    {cb.booking_id != null && <Badge variant="blue">#{cb.booking_id}</Badge>}
                  </div>
                  {cb.note && <p className="text-sm text-slate-600 dark:text-slate-400">{cb.note}</p>}
                  <p className="text-xs text-slate-400">{formatIST(cb.created_at, lang)}</p>
                </div>

                {cb.status === 'open' && (
                  <div className="flex flex-wrap gap-2">
                    <ActionGuard module="bookings" action="create">
                      <Button
                        size="sm"
                        onClick={() =>
                          navigate(
                            `/bookings/new?phone=${cb.phone}&callback_id=${cb.id}${
                              cb.farmer_id ? `&farmer_id=${cb.farmer_id}` : ''
                            }`
                          )
                        }
                      >
                        <CalendarPlus className="h-4 w-4" />
                        {t('staff.callbacks.bookNow')}
                      </Button>
                    </ActionGuard>

                    <ActionGuard module="callbacks" action="update">
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={actionMutation.isPending}
                        onClick={() => actionMutation.mutate({ id: cb.id, action: 'no_booking' })}
                      >
                        <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                        {t('staff.callbacks.noBooking')}
                      </Button>
                      <Button
                        variant="warning"
                        size="sm"
                        disabled={actionMutation.isPending}
                        onClick={() => actionMutation.mutate({ id: cb.id, action: 'not_reachable' })}
                      >
                        <PhoneOff className="h-4 w-4" />
                        {t('staff.callbacks.notReachable')}
                      </Button>
                    </ActionGuard>
                  </div>
                )}
              </CardContent>
            </Card>
          )}</ShowMoreList>
        </div>
      )}
    </div>
  );
}
