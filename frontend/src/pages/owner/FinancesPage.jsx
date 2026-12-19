import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Landmark } from 'lucide-react';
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

  const updateMutation = useMutation({
    mutationFn: ({ id, status }) => updateFinanceStatus(id, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['finances'] });
      queryClient.invalidateQueries({ queryKey: ['owner-report'] });
      pushToast({ variant: 'success', title: 'Finance status updated.' });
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

      <div className="space-y-3">
        {items.map((f) => (
          <Card key={f.id}>
            <CardContent className="flex flex-col justify-between gap-3 p-5 sm:flex-row sm:items-center">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant={f.type === 'subsidy' ? 'emerald' : 'outline'}>
                    {f.type === 'subsidy' ? '40% Subsidy' : 'Loan EMI'}
                  </Badge>
                  <span className="font-mono text-xs font-bold text-slate-500">{f.machine_code}</span>
                  <StatusBadge status={f.status} />
                </div>
                <p className="text-base font-semibold text-slate-900 dark:text-slate-100">{f.title}</p>
                <p className="text-xs text-slate-500">Due: {formatISTDate(f.due_date, lang)}</p>
              </div>

              <div className="flex items-center gap-3">
                <p className="text-lg font-bold text-slate-900 dark:text-slate-100">{formatINR(f.amount)}</p>
                {f.status === 'pending' && (
                  <ActionGuard module="finances" action="update">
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
                  </ActionGuard>
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
