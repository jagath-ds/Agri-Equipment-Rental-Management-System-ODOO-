import { useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Download, Printer, TrendingUp } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { API_PATHS } from '@/api/config';
import { useApiQuery } from '@/hooks/useApiQuery';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { formatINR, formatISTDate } from '@/lib/format';
import { villageName } from '@/lib/names';
import { ShowMoreList } from '@/components/shared/ShowMoreList';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';

async function downloadServerCsv(period) {
  const blob = await apiRequest(`${API_PATHS.reports}/machines`, {
    params: { period, format: 'csv' },
    asBlob: true,
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `dharti-report-${period}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

// Owner Dashboard with Today/Week/Season tabs, Recharts bar chart, per-machine P&L, dues, operator pay & CSV export.
export function OwnerDashboardPage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const [period, setPeriod] = useState('season');

  const { data, isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['owner-report', period],
    path: API_PATHS.reports,
    params: { period },
  });

  const { data: villageDues = [], isError: vdError, error: vdErr, refetch: refetchVd } = useApiQuery({
    queryKey: ['village-dues'],
    path: API_PATHS.villageDues,
  });

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  const pnl = data?.pnl || {};
  const perMachine = data?.per_machine || [];
  const dues = data?.dues || [];
  const opPay = data?.operator_pay || [];
  const toolsSummary = data?.tools_summary || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            <TrendingUp className="h-6 w-6 text-emerald-600" />
            {t('owner.title')}
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            {t('owner.subtitle')}
            {data?.from_date && data?.to_date ? ` • ${formatISTDate(data.from_date, lang)} – ${formatISTDate(data.to_date, lang)}` : ''}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-xl bg-slate-100 p-1 dark:bg-slate-800">
            {['today', 'week', 'season'].map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => setPeriod(p)}
                className={`cursor-pointer rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  period === p
                    ? 'bg-white text-emerald-700 shadow-sm dark:bg-slate-900 dark:text-emerald-400'
                    : 'text-slate-600 hover:text-slate-900 dark:text-slate-400'
                }`}
              >
                {t(`owner.${p}`)}
              </button>
            ))}
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={() => downloadServerCsv(period).catch((err) => pushToast({ variant: 'error', title: err.message }))}
          >
            <Download className="h-4 w-4" />
            {t('owner.exportCsv')}
          </Button>
          <Button variant="outline" size="sm" onClick={() => window.print()}>
            <Printer className="h-4 w-4" />
            {t('owner.print')}
          </Button>
        </div>
      </div>

      {/* P&L KPI strip */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Card>
          <CardContent className="p-4">
            <p className="text-xs font-medium text-slate-500 uppercase">{t('owner.income')}</p>
            <p className="mt-1 text-2xl font-bold text-emerald-700 dark:text-emerald-400">{formatINR(pnl.income)}</p>
            <p className="mt-0.5 text-[11px] text-slate-500">{t('owner.received')}: {formatINR(pnl.collected)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs font-medium text-slate-500 uppercase">{t('owner.costs')} (incl. EMI)</p>
            <p className="mt-1 text-2xl font-bold text-amber-700 dark:text-amber-400">{formatINR(pnl.total_cost)}</p>
            <p className="mt-0.5 text-[11px] text-slate-500">EMI: {formatINR(pnl.emis_paid)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs font-medium text-slate-500 uppercase">{t('owner.profit')}</p>
            <p className={`mt-1 text-2xl font-bold ${(pnl.profit ?? 0) >= 0 ? 'text-emerald-700 dark:text-emerald-400' : 'text-red-700'}`}>
              {formatINR(pnl.profit)}
            </p>
            <p className="mt-0.5 text-[11px] text-slate-500" title={pnl.true_pl_note}>
              True profit: {formatINR(pnl.true_profit)}
            </p>
          </CardContent>
        </Card>
        <Card className="border-red-200 dark:border-red-900">
          <CardContent className="p-4">
            <p className="text-xs font-medium text-slate-500 uppercase">{t('owner.dues')}</p>
            <p className="mt-1 text-2xl font-bold text-red-700 dark:text-red-400">{formatINR(data?.total_dues)}</p>
            {pnl.subsidies_received > 0 && (
              <p className="mt-0.5 text-[11px] text-emerald-700">Subsidy: {formatINR(pnl.subsidies_received)}</p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Recharts Bar Chart */}
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-base">{t('owner.chartTitle')}</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={perMachine} margin={{ top: 8, right: 12, left: 0, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                <XAxis dataKey="code" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v) => formatINR(v)} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="income" name={t('owner.income')} fill="#059669" radius={[4, 4, 0, 0]} />
                <Bar dataKey="cost" name={t('owner.costs')} fill="#f59e0b" radius={[4, 4, 0, 0]} />
                <Bar dataKey="profit" name={t('owner.profit')} fill="#0ea5e9" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>

      {/* Per Machine table */}
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-base">{t('owner.perMachineTitle')}</CardTitle>
        </CardHeader>
        <CardContent className="overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead className="border-y border-slate-200 bg-slate-50 text-xs font-semibold text-slate-500 uppercase dark:border-slate-800 dark:bg-slate-800/60">
              <tr>
                <th className="px-4 py-3">Machine</th>
                <th className="px-4 py-3 text-right">Income</th>
                <th className="px-4 py-3 text-right">Diesel</th>
                <th className="px-4 py-3 text-right">Repairs</th>
                <th className="px-4 py-3 text-right">Op Pay</th>
                <th className="px-4 py-3 text-right">EMI</th>
                <th className="px-4 py-3 text-right">Profit</th>
                <th className="px-4 py-3 text-right">Hrs</th>
                <th className="px-4 py-3 text-right">Util %</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {perMachine.map((m) => (
                <tr key={m.code} className={m.idle ? 'bg-amber-50/60 dark:bg-amber-950/20' : ''}>
                  <td className="px-4 py-2.5 font-medium whitespace-nowrap">
                    <span className="font-mono font-bold">{m.code}</span>{' '}
                    {m.idle && <Badge variant="amber">{t('owner.idleBadge')}</Badge>}
                  </td>
                  <td className="px-4 py-2.5 text-right">{formatINR(m.income)}</td>
                  <td className="px-4 py-2.5 text-right">{formatINR(m.diesel)}</td>
                  <td className="px-4 py-2.5 text-right">{formatINR(m.repairs)}</td>
                  <td className="px-4 py-2.5 text-right">{formatINR(m.op_pay)}</td>
                  <td className="px-4 py-2.5 text-right">{formatINR(m.emis)}</td>
                  <td className={`px-4 py-2.5 text-right font-semibold ${m.profit >= 0 ? 'text-emerald-700 dark:text-emerald-400' : 'text-red-700'}`}>
                    {formatINR(m.profit)}
                  </td>
                  <td className="px-4 py-2.5 text-right">{m.hours}h</td>
                  <td className="px-4 py-2.5 text-right">{m.utilization}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2 xl:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">{t('owner.villageDuesTitle')}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {vdError ? (
              <NetworkErrorState message={vdErr?.message} onRetry={() => refetchVd()} />
            ) : villageDues.length === 0 ? (
              <p className="text-xs text-slate-500">—</p>
            ) : (
              <ShowMoreList items={villageDues} step={8}>{(d, idx) => (
                <div key={`${d.village}-${idx}`} className="flex items-center justify-between gap-2 rounded-lg border border-slate-100 p-2.5 text-xs dark:border-slate-800">
                  <div>
                    <p className="font-semibold">{villageName(d.village, lang)}</p>
                    <p className="text-slate-500">{t('owner.villageDuesLine', { farmers: d.farmers, bills: d.unpaid_bills })}</p>
                  </div>
                  <span className="font-bold text-red-700 dark:text-red-400">{formatINR(d.due_amount)}</span>
                </div>
              )}</ShowMoreList>
            )}
          </CardContent>
        </Card>

        {/* Dues */}
        <Card className="lg:col-span-1">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">{t('owner.duesTitle')}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {dues.length === 0 ? (
              <p className="text-xs text-slate-500">—</p>
            ) : (
              <ShowMoreList items={dues} step={8}>{(d) => (
                <div key={d.bill_id} className="flex items-center justify-between gap-2 rounded-lg border border-slate-100 p-2.5 text-xs dark:border-slate-800">
                  <div>
                    <p className="font-semibold">{d.farmer_name}</p>
                    <p className="text-slate-500">{villageName(d.village, lang)} • {formatISTDate(d.created_at, lang)}</p>
                  </div>
                  <span className="font-bold text-red-700 dark:text-red-400">{formatINR(d.due_amount)}</span>
                </div>
              )}</ShowMoreList>
            )}
          </CardContent>
        </Card>

        {/* Operator Pay */}
        <Card className="lg:col-span-1">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">{t('owner.opPayTitle')}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {opPay.length === 0 ? (
              <p className="text-xs text-slate-500">—</p>
            ) : (
              opPay.map((op) => (
                <div key={op.id} className="flex items-center justify-between gap-2 rounded-lg border border-slate-100 p-2.5 text-xs dark:border-slate-800">
                  <div>
                    <p className="font-semibold">{op.name}</p>
                    <p className="text-slate-500">{op.hours}h × {formatINR(op.hourly_wage)}/h</p>
                  </div>
                  <span className="font-bold text-emerald-700 dark:text-emerald-400">{formatINR(op.pay)}</span>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        {/* Tools Summary */}
        <Card className="lg:col-span-1">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">{t('owner.toolsSummary')}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div className="flex items-center justify-between rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
              <span>{t('owner.depositsHeld')}</span>
              <strong>{formatINR(toolsSummary.deposits_held)}</strong>
            </div>
            <div className="flex items-center justify-between rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
              <span>{t('owner.lateReturns')}</span>
              <strong className="text-amber-700 dark:text-amber-400">{toolsSummary.late_returns}</strong>
            </div>
            <div className="flex items-center justify-between rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
              <span>{t('owner.damageCollected')}</span>
              <strong>{formatINR(toolsSummary.damage_collected)}</strong>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
