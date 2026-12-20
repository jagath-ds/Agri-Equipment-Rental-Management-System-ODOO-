import { Receipt } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { useApiQuery } from '@/hooks/useApiQuery';
import { usePermissions } from '@/hooks/usePermissions';
import { useI18n } from '@/i18n';
import { machineName, unitName } from '@/lib/names';
import { formatINR, formatISTDate } from '@/lib/format';
import { ShowMoreList } from '@/components/shared/ShowMoreList';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Card, CardContent } from '@/components/ui/Card';

// Read-only itemised bills & khata view; all totals come straight from the backend (GST always ₹0).
export function BillsPage() {
  const { t, lang } = useI18n();
  const allScope = usePermissions().isAllScope('bills');

  const { data, isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['bills'],
    path: API_PATHS.bills,
    refetchInterval: 10000,
  });

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  const summary = data?.summary || { total_due: 0, total_paid: 0, count: 0 };
  const items = data?.items || [];

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">{t('bills.title')}</h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('bills.subtitle')}</p>
      </div>

      {/* Summary cards directly from API */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <Card className={summary.total_due > 0 ? 'border-red-200 bg-red-50/50 dark:border-red-900 dark:bg-red-950/30' : ''}>
          <CardContent className="p-4">
            <p className="text-xs font-medium text-slate-500 uppercase dark:text-slate-400">{t('bills.totalDue')}</p>
            <p className="mt-1 text-2xl font-bold text-red-700 dark:text-red-400">{formatINR(summary.total_due)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs font-medium text-slate-500 uppercase dark:text-slate-400">{t('bills.totalPaid')}</p>
            <p className="mt-1 text-2xl font-bold text-emerald-700 dark:text-emerald-400">
              {formatINR(summary.total_paid)}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs font-medium text-slate-500 uppercase dark:text-slate-400">{t('bills.totalBills')}</p>
            <p className="mt-1 text-2xl font-bold text-slate-900 dark:text-slate-100">{summary.count}</p>
          </CardContent>
        </Card>
      </div>

      {items.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <Receipt className="mb-3 h-10 w-10 text-emerald-600" />
            <p className="text-base font-semibold text-slate-900 dark:text-slate-100">{t('bills.emptyTitle')}</p>
            <p className="mt-1 max-w-xs text-sm text-slate-500 dark:text-slate-400">{t('bills.emptyDesc')}</p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          <ShowMoreList items={items}>{(bill) => (
            <Card key={bill.id}>
              <CardContent className="space-y-3 p-5">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">
                      {machineName(bill.description, lang)}
                    </h3>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      {allScope && `${(lang === 'hi' && bill.farmer_name_hi) || bill.farmer_name} • `}
                      Bill #{bill.id} • {formatISTDate(bill.created_at, lang)}
                    </p>
                  </div>
                  <StatusBadge status={bill.status} />
                </div>

                <div className="grid grid-cols-2 gap-2 rounded-xl bg-slate-50 p-3 text-xs sm:grid-cols-4 dark:bg-slate-800/60">
                  <div>
                    <p className="text-slate-500">{t('bills.qty')}</p>
                    <p className="font-semibold text-slate-900 dark:text-slate-100">
                      {bill.qty} {unitName(bill.unit, lang)}
                    </p>
                  </div>
                  <div>
                    <p className="text-slate-500">{t('bills.rate')}</p>
                    <p className="font-semibold text-slate-900 dark:text-slate-100">
                      {formatINR(bill.rate)} / {unitName(bill.unit, lang)}
                    </p>
                  </div>
                  <div>
                    <p className="text-slate-500">{t('bills.gst')}</p>
                    <p className="font-semibold text-emerald-700 dark:text-emerald-400">
                      {formatINR(bill.gst_amount ?? 0)}
                    </p>
                  </div>
                  {bill.meter_start !== null && bill.meter_start !== undefined && (
                    <div>
                      <p className="text-slate-500">{t('bills.meter')}</p>
                      <p className="font-semibold text-slate-900 dark:text-slate-100">
                        {bill.meter_start} → {bill.meter_end}
                      </p>
                    </div>
                  )}
                  {bill.stuck_hours > 0 && (
                    <div>
                      <p className="text-slate-500">{t('bills.stuckRemoved')}</p>
                      <p className="font-semibold text-amber-700 dark:text-amber-400">
                        −{bill.stuck_hours} {t('bills.hours')}
                      </p>
                    </div>
                  )}
                  {bill.discount > 0 && (
                    <div>
                      <p className="text-slate-500">{t('bills.discount')}</p>
                      <p className="font-semibold text-emerald-700 dark:text-emerald-400">
                        −{formatINR(bill.discount)}
                      </p>
                    </div>
                  )}
                  {bill.late_fee > 0 && (
                    <div>
                      <p className="text-slate-500">{t('bills.lateFee')}</p>
                      <p className="font-semibold text-red-700 dark:text-red-400">{formatINR(bill.late_fee)}</p>
                    </div>
                  )}
                  {bill.damage_fee > 0 && (
                    <div>
                      <p className="text-slate-500">{t('bills.damageFee')}</p>
                      <p className="font-semibold text-red-700 dark:text-red-400">{formatINR(bill.damage_fee)}</p>
                    </div>
                  )}
                  {bill.deposit_adjusted > 0 && (
                    <div>
                      <p className="text-slate-500">{t('bills.depositAdjusted')}</p>
                      <p className="font-semibold text-emerald-700 dark:text-emerald-400">
                        −{formatINR(bill.deposit_adjusted)}
                      </p>
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-sm dark:border-slate-800">
                  <div className="flex flex-wrap items-center gap-4">
                    <span>
                      {t('bills.totalAmount')}:{' '}
                      <strong className="text-slate-900 dark:text-slate-100">{formatINR(bill.amount)}</strong>
                    </span>
                    <span className="text-emerald-700 dark:text-emerald-400">
                      {t('bills.paid')}: <strong>{formatINR(bill.paid_amount)}</strong>
                    </span>
                  </div>
                  <span
                    className={
                      bill.due_amount > 0
                        ? 'font-bold text-red-700 dark:text-red-400'
                        : 'font-semibold text-emerald-700 dark:text-emerald-400'
                    }
                  >
                    {t('bills.due')}: {formatINR(bill.due_amount)}
                  </span>
                </div>
              </CardContent>
            </Card>
          )}</ShowMoreList>
        </div>
      )}
    </div>
  );
}
