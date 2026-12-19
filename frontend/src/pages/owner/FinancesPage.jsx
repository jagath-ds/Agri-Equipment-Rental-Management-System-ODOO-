import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Landmark, Trash2 } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { API_PATHS } from '@/api/config';
import { updateFinanceStatus } from '@/api/admin';
import { useApiQuery } from '@/hooks/useApiQuery';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { formatINR, formatISTDate } from '@/lib/format';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';

// Finances screen tracking tractor/harvester loan EMIs and 40% harvester subsidy claims.
export function FinancesPage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();

  const { data: items = [], isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['finances'],
    path: API_PATHS.finances,
  });

  const invalidate = () => {
    ['finances', 'owner-report', 'audit-logs'].forEach((key) =>
      queryClient.invalidateQueries({ queryKey: [key] })
    );
  };

  const updateMutation = useMutation({
    mutationFn: ({ id, status }) => updateFinanceStatus(id, status),
    onSuccess: () => {
      invalidate();
      pushToast({ variant: 'success', title: t('owner.financeSaved') });
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id) => apiRequest(`${API_PATHS.finances}/${id}`, { method: 'DELETE' }),
    onSuccess: () => {
      invalidate();
      pushToast({ variant: 'success', title: t('admin.removed') });
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
          <Landmark className="h-6 w-6 text-emerald-600" />
          {t('owner.financesTitle')}
        </h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('owner.financesSubtitle')}</p>
      </div>

      {items.length === 0 ? (
        <Card>
          <CardContent className="py-10 text-center text-sm text-slate-500">—</CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          {items.map((f) => (
            <Card key={f.id}>
              <CardContent className="flex flex-col justify-between gap-3 p-5 sm:flex-row sm:items-center">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant={f.type === 'subsidy' ? 'emerald' : 'outline'}>
                      {f.type === 'subsidy' ? '40% Subsidy' : 'Loan EMI'}
                    </Badge>
                    {f.machine_code && <span className="font-mono text-xs font-bold text-slate-500">{f.machine_code}</span>}
                    <StatusBadge status={f.status} />
                  </div>
                  <p className="text-base font-semibold text-slate-900 dark:text-slate-100">{f.title}</p>
                  <p className="text-xs text-slate-500">
                    Due: {formatISTDate(f.due_date, lang)}
                    {f.interest_part > 0 ? ` • Interest: ${formatINR(f.interest_part)}` : ''}
                    {f.paid_at ? ` • ${t(`status.${f.status}`)}: ${formatISTDate(f.paid_at, lang)}` : ''}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <p className="text-lg font-bold text-slate-900 dark:text-slate-100">{formatINR(f.amount)}</p>
                  <ActionGuard module="finances" action="update" requireAllScope>
                    {f.status === 'pending' ? (
                      <Button
                        size="sm"
                        disabled={updateMutation.isPending}
                        onClick={() =>
                          updateMutation.mutate({
                            id: f.id,
                            status: f.type === 'subsidy' ? 'received' : 'paid',
                          })
                        }
                      >
                        {f.type === 'subsidy' ? t('owner.markReceived') : t('owner.markPaid')}
                      </Button>
                    ) : (
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={updateMutation.isPending}
                        onClick={() => updateMutation.mutate({ id: f.id, status: 'pending' })}
                      >
                        {t('status.pending')}
                      </Button>
                    )}
                  </ActionGuard>
                  <ActionGuard module="finances" action="delete" requireAllScope>
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label={t('admin.remove')}
                      disabled={deleteMutation.isPending}
                      onClick={() => window.confirm(t('admin.confirmRemove')) && deleteMutation.mutate(f.id)}
                    >
                      <Trash2 className="h-4 w-4 text-red-600" />
                    </Button>
                  </ActionGuard>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
