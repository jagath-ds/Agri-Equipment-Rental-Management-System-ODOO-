import { Link, useNavigate } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Bell,
  Check,
  CloudRain,
  Receipt,
  Sparkles,
  Wrench,
} from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { markNotificationRead, respondToNotification } from '@/api/farmer';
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
import { Card, CardContent } from '@/components/ui/Card';

const ACTIONABLE_TYPES = new Set(['rain', 'repair']);

function typeBadgeVariant(type) {
  if (type === 'rain' || type === 'conflict') return 'amber';
  if (type === 'repair' || type === 'breakdown') return 'red';
  if (type === 'confirm' || type === 'straw_reaper') return 'emerald';
  return 'default';
}

// Hindi + English notifications feed with interactive Keep / Reschedule / Cancel and Straw Reaper CTAs.
export function NotificationsPage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();
  const navigate = useNavigate();

  const { data: items = [], isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['notifications'],
    path: API_PATHS.notifications,
    params: { mine: true },
    refetchInterval: 8000,
  });

  const readMutation = useMutation({
    mutationFn: markNotificationRead,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const respondMutation = useMutation({
    mutationFn: ({ id, response }) => respondToNotification(id, response),
    onSuccess: (saved) => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      queryClient.invalidateQueries({ queryKey: ['bookings'] });
      queryClient.invalidateQueries({ queryKey: ['booking'] });
      queryClient.invalidateQueries({ queryKey: ['availability'] });
      queryClient.invalidateQueries({ queryKey: ['callbacks'] });
      queryClient.invalidateQueries({ queryKey: ['operator-jobs'] });
      if (saved.response === 'reschedule') navigate(`/bookings?reschedule=${saved.booking_id}`);
      pushToast({ variant: 'success', title: t('notifications.replySaved') });
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
          {t('notifications.title')}
        </h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('notifications.subtitle')}</p>
      </div>

      {items.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <Bell className="mb-3 h-10 w-10 text-emerald-600" />
            <p className="text-base font-semibold text-slate-900 dark:text-slate-100">
              {t('notifications.emptyTitle')}
            </p>
            <p className="mt-1 max-w-xs text-sm text-slate-500 dark:text-slate-400">
              {t('notifications.emptyDesc')}
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          <ShowMoreList items={items}>{(n) => {
            const isActionable = ACTIONABLE_TYPES.has(n.type) && n.booking_id;
            const primaryText = lang === 'hi' ? n.text_hi : n.text_en;
            const secondaryText = lang === 'hi' ? n.text_en : n.text_hi;
            return (
              <Card
                key={n.id}
                className={
                  !n.is_read
                    ? 'border-emerald-300 ring-1 ring-emerald-500/20 dark:border-emerald-800'
                    : ''
                }
              >
                <CardContent className="space-y-3 p-5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Badge variant={typeBadgeVariant(n.type)}>
                        {n.type === 'rain' && <CloudRain className="h-3 w-3" />}
                        {n.type === 'repair' && <Wrench className="h-3 w-3" />}
                        {n.type === 'straw_reaper' && <Sparkles className="h-3 w-3" />}
                        {t(`notifications.types.${n.type}`, { defaultValue: n.type })}
                      </Badge>
                      {!n.is_read && <Badge variant="emerald">{t('notifications.unread')}</Badge>}
                    </div>

                    <div className="flex items-center gap-2">
                      <span className="text-xs text-slate-500 dark:text-slate-400">
                        {formatIST(n.created_at, lang)}
                      </span>
                      {!n.is_read && (
                        <Button
                          variant="ghost"
                          size="sm"
                          disabled={readMutation.isPending}
                          onClick={() => readMutation.mutate(n.id)}
                        >
                          <Check className="h-3.5 w-3.5" />
                          {t('notifications.markRead')}
                        </Button>
                      )}
                    </div>
                  </div>

                  <div className="space-y-1">
                    <p className="text-sm font-medium leading-relaxed text-slate-900 dark:text-slate-100">
                      {primaryText}
                    </p>
                    {secondaryText && (
                      <p className="text-xs leading-relaxed text-slate-500 dark:text-slate-400">{secondaryText}</p>
                    )}
                  </div>

                  {/* Interactive Keep / Reschedule / Cancel buttons for rain, conflict, repair alerts */}
                  {isActionable && (
                    <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3 dark:border-slate-800">
                      {n.response ? (
                        <div className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-400">
                          <span>{t('notifications.yourReply')}</span>
                          <StatusBadge status={n.response} />
                        </div>
                      ) : (
                        <ActionGuard module="notifications" action="update">
                          <div className="flex flex-wrap gap-2">
                            <Button
                              size="md"
                              disabled={respondMutation.isPending}
                              onClick={() => respondMutation.mutate({ id: n.id, response: 'keep' })}
                            >
                              {t('notifications.keep')}
                            </Button>
                            <Button
                              variant="warning"
                              size="md"
                              disabled={respondMutation.isPending}
                              onClick={() => respondMutation.mutate({ id: n.id, response: 'reschedule' })}
                            >
                              {t('notifications.reschedule')}
                            </Button>
                            <Button
                              variant="danger"
                              size="md"
                              disabled={respondMutation.isPending}
                              onClick={() => respondMutation.mutate({ id: n.id, response: 'cancel' })}
                            >
                              {t('notifications.cancel')}
                            </Button>
                          </div>
                        </ActionGuard>
                      )}
                    </div>
                  )}

                  {/* Straw reaper post-harvest suggestion CTA */}
                  {n.type === 'straw_reaper' && (
                    <ActionGuard module="bookings" action="create">
                      <div className="border-t border-slate-100 pt-3 dark:border-slate-800">
                        <Link to="/bookings/new?type=straw_reaper">
                          <Button size="md" className="w-full sm:w-auto">
                            <Sparkles className="h-4 w-4" />
                            {t('notifications.bookStrawReaper')}
                          </Button>
                        </Link>
                      </div>
                    </ActionGuard>
                  )}

                  {/* Payment reminder shortcut */}
                  {(n.type === 'reminder' || n.type === 'bill') && (
                    <ActionGuard module="bills" action="read">
                      <div className="border-t border-slate-100 pt-3 dark:border-slate-800">
                        <Link to="/bills">
                          <Button variant="outline" size="md">
                            <Receipt className="h-4 w-4" />
                            {t('notifications.viewBills')}
                          </Button>
                        </Link>
                      </div>
                    </ActionGuard>
                  )}
                </CardContent>
              </Card>
            );
          }}</ShowMoreList>
        </div>
      )}
    </div>
  );
}
