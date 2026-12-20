import { useEffect, useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { BellRing, IndianRupee, Printer, Wallet } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { recordPayment, sendPaymentReminders } from '@/api/staff';
import { useApiQuery } from '@/hooks/useApiQuery';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { machineName, unitName } from '@/lib/names';
import { formatINR, formatIST, formatISTDate } from '@/lib/format';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { FormDialog } from '@/components/shared/FormDialog';
import { ShowMoreList } from '@/components/shared/ShowMoreList';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

// Staff Billing Desk: unpaid bills, part/full cash or UPI payments, print bill, and payment reminders.
export function BillingDeskPage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();

  const [payTarget, setPayTarget] = useState(null);
  const [amount, setAmount] = useState('');
  const [mode, setMode] = useState('upi');
  const [printId, setPrintId] = useState(null);

  useEffect(() => {
    if (!printId) return undefined;
    const clear = () => setPrintId(null);
    window.addEventListener('afterprint', clear);
    window.print();
    return () => window.removeEventListener('afterprint', clear);
  }, [printId]);

  const { data: billsData, isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['bills'],
    path: API_PATHS.bills,
  });
  const { data: payments = [] } = useApiQuery({
    queryKey: ['payments'],
    path: API_PATHS.payments,
  });

  const payMutation = useMutation({
    mutationFn: recordPayment,
    onSuccess: () => {
      ['bills', 'payments', 'owner-report', 'village-dues', 'audit-logs'].forEach((key) =>
        queryClient.invalidateQueries({ queryKey: [key] })
      );
      pushToast({ variant: 'success', title: t('staff.billing.paymentSaved') });
      setPayTarget(null);
      setAmount('');
    },
    onError: (err) => {
      if (err.status === 409) {
        queryClient.invalidateQueries({ queryKey: ['bills'] });
        queryClient.invalidateQueries({ queryKey: ['payments'] });
      }
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const remindMutation = useMutation({
    mutationFn: sendPaymentReminders,
    onSuccess: (res) => {
      ['notifications', 'sms-messages', 'audit-logs', 'system-status'].forEach((key) =>
        queryClient.invalidateQueries({ queryKey: [key] })
      );
      pushToast({ variant: 'success', title: t('staff.billing.remindersSent', { count: res.count }) });
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  const summary = billsData?.summary || { total_due: 0, total_paid: 0, count: 0 };
  const bills = billsData?.items || [];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            <Wallet className="h-6 w-6 text-emerald-600" />
            {t('staff.billing.title')}
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('staff.billing.subtitle')}</p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button variant="outline" className="print:hidden" onClick={() => window.print()}>
            <Printer className="h-4 w-4" />
            {t('staff.billing.printBill')}
          </Button>
          <ActionGuard module="bills" action="update" requireAllScope>
            <Button
              variant="warning"
              className="print:hidden"
              disabled={remindMutation.isPending}
              onClick={() => window.confirm(`${t('staff.billing.sendReminders')}?`) && remindMutation.mutate()}
            >
              <BellRing className="h-4 w-4" />
              {t('staff.billing.sendReminders')}
            </Button>
          </ActionGuard>
        </div>
      </div>

      {/* Totals */}
      <div className={`${printId ? 'print:hidden ' : ''}grid grid-cols-1 gap-3 sm:grid-cols-3`}>
        <Card className="border-red-200 dark:border-red-900">
          <CardContent className="p-4">
            <p className="text-xs text-slate-500 uppercase">{t('bills.totalDue')}</p>
            <p className="mt-1 text-2xl font-bold text-red-700 dark:text-red-400">{formatINR(summary.total_due)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-slate-500 uppercase">{t('bills.totalPaid')}</p>
            <p className="mt-1 text-2xl font-bold text-emerald-700 dark:text-emerald-400">{formatINR(summary.total_paid)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-slate-500 uppercase">{t('bills.totalBills')}</p>
            <p className="mt-1 text-2xl font-bold">{summary.count}</p>
          </CardContent>
        </Card>
      </div>

      {/* Bills list */}
      <div className="space-y-3">
        <ShowMoreList items={bills}>{(bill) => (
          <Card key={bill.id} className={printId && printId !== bill.id ? 'print:hidden' : ''}>
            <CardContent className="flex flex-col justify-between gap-3 p-4 sm:flex-row sm:items-center">
              <div className="min-w-0 space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-xs font-bold text-slate-500">Bill #{bill.id}</span>
                  <StatusBadge status={bill.status} />
                </div>
                <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                  {(lang === 'hi' && bill.farmer_name_hi) || bill.farmer_name} • {machineName(bill.description, lang)}
                </p>
                <p className="text-xs text-slate-600 dark:text-slate-400">
                  {bill.qty} {unitName(bill.unit, lang)} × {formatINR(bill.rate)}
                  {bill.discount > 0 && ` − ${formatINR(bill.discount)}`}
                  {bill.meter_end != null && ` • ${t('bills.meter')}: ${bill.meter_start} → ${bill.meter_end}`}
                  {bill.stuck_hours > 0 && ` • ${t('bills.stuckRemoved')}: ${bill.stuck_hours}`}
                  {bill.late_fee > 0 && ` • ${t('bills.lateFee')}: ${formatINR(bill.late_fee)}`}
                  {bill.damage_fee > 0 && ` • ${t('bills.damageFee')}: ${formatINR(bill.damage_fee)}`}
                  {bill.deposit_adjusted > 0 && ` • ${t('bills.depositAdjusted')}: −${formatINR(bill.deposit_adjusted)}`}
                </p>
                <p className="text-xs text-slate-500">
                  {formatISTDate(bill.created_at, lang)} • {t('bills.totalAmount')}: {formatINR(bill.amount)} • {t('bills.paid')}: {formatINR(bill.paid_amount)} • GST ₹0
                </p>
              </div>

              <div className="flex items-center gap-3">
                <div className="text-right">
                  <p className="text-[11px] text-slate-500">{t('bills.due')}</p>
                  <p className={`text-base font-bold ${bill.due_amount > 0 ? 'text-red-700 dark:text-red-400' : 'text-emerald-700'}`}>
                    {formatINR(bill.due_amount)}
                  </p>
                </div>
                <Button
                  variant="ghost"
                  size="icon"
                  className="print:hidden"
                  aria-label={`${t('staff.billing.printBill')} #${bill.id}`}
                  onClick={() => setPrintId(bill.id)}
                >
                  <Printer className="h-4 w-4" />
                </Button>
                {bill.due_amount > 0 && (
                  <ActionGuard module="payments" action="create" requireAllScope>
                    <Button
                      size="sm"
                      className="print:hidden"
                      onClick={() => {
                        setPayTarget(bill);
                        setAmount(String(bill.due_amount));
                      }}
                    >
                      <IndianRupee className="h-4 w-4" />
                      {t('staff.billing.recordPayment')}
                    </Button>
                  </ActionGuard>
                )}
              </div>
            </CardContent>
          </Card>
        )}</ShowMoreList>
      </div>

      {/* Recent payments */}
      <Card className="print:hidden">
        <CardHeader className="pb-2">
          <CardTitle className="text-base">{t('staff.billing.recentPayments')}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <ShowMoreList items={payments} step={10}>{(p) => (
            <div
              key={p.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-100 px-3 py-2 text-xs dark:border-slate-800"
            >
              <span>
                <strong>{(lang === 'hi' && p.farmer_name_hi) || p.farmer_name}</strong> • Bill #{p.bill_id} • {p.mode.toUpperCase()}
              </span>
              <span className="font-semibold text-emerald-700 dark:text-emerald-400">
                {formatINR(p.amount)} • {formatIST(p.created_at, lang)}
              </span>
            </div>
          )}</ShowMoreList>
        </CardContent>
      </Card>

      {/* Record payment dialog */}
      <FormDialog
        open={Boolean(payTarget)}
        title={`${t('staff.billing.recordPayment')} — Bill #${payTarget?.id}`}
        onClose={() => setPayTarget(null)}
        submitting={payMutation.isPending}
        onSubmit={() =>
          payMutation.mutate({ bill_id: payTarget.id, amount: Number(amount), mode })
        }
      >
        <div>
          <label className="mb-1 block text-xs font-medium">{t('staff.billing.amount')}</label>
          <Input
            type="number"
            min="0.01"
            step="0.01"
            max={payTarget?.due_amount || undefined}
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            required
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium">{t('staff.billing.mode')}</label>
          <div className="grid grid-cols-2 gap-2">
            {['upi', 'cash'].map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setMode(m)}
                className={`h-10 cursor-pointer rounded-lg border text-sm font-semibold ${
                  mode === m
                    ? 'border-emerald-600 bg-emerald-50 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300'
                    : 'border-slate-200 dark:border-slate-700'
                }`}
              >
                {t(`staff.billing.${m}`)}
              </button>
            ))}
          </div>
        </div>
      </FormDialog>
    </div>
  );
}
