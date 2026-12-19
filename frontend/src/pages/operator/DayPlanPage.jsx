import { Link } from 'react-router-dom';
import { CalendarClock, ChevronRight, MapPin, Tractor, User } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { useApiQuery } from '@/hooks/useApiQuery';
import { useI18n } from '@/i18n';
import { machineName, villageName } from '@/lib/names';
import { formatIST, formatISTTime } from '@/lib/format';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';

// Mobile-first Operator Day Plan listing assigned jobs in order (no prices exposed).
export function DayPlanPage() {
  const { t, lang } = useI18n();

  const { data: jobs = [], isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['operator-jobs'],
    path: API_PATHS.jobs,
    refetchInterval: 8000,
  });

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
          {t('operator.dayPlan.title')}
        </h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('operator.dayPlan.subtitle')}</p>
      </div>

      {jobs.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <Tractor className="mb-3 h-10 w-10 text-emerald-600" />
            <p className="text-base font-semibold text-slate-900 dark:text-slate-100">
              {t('operator.dayPlan.empty')}
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          {jobs.map((job, idx) => (
            <Card key={job.booking_id} className="overflow-hidden">
              <CardContent className="space-y-3 p-5">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="text-base font-bold text-slate-900 dark:text-slate-100">
                      #{idx + 1} • {(lang === 'hi' && job.farmer_name_hi) || job.farmer_name}
                    </p>
                    <p className="mt-0.5 flex items-center gap-1 text-sm text-slate-600 dark:text-slate-400">
                      <MapPin className="h-4 w-4 shrink-0 text-emerald-600" />
                      {villageName(job.village_name, lang)} — {job.field_name} ({job.acres}{' '}
                      {t('operator.dayPlan.acres')})
                    </p>
                  </div>
                  <StatusBadge status={job.status} />
                </div>

                <div className="flex flex-wrap items-center gap-4 text-sm text-slate-700 dark:text-slate-300">
                  <span className="inline-flex items-center gap-1.5 font-medium">
                    <Tractor className="h-4 w-4 text-emerald-600" />
                    {machineName(job.machine_type, lang)} ({job.machine_code}
                    {job.tractor_code ? ` + ${job.tractor_code}` : ''})
                  </span>
                  <span className="inline-flex items-center gap-1.5 text-xs text-slate-500">
                    <CalendarClock className="h-4 w-4" />
                    {formatIST(job.start_at, lang)} – {formatISTTime(job.end_at, lang)}
                  </span>
                  <span className="inline-flex items-center gap-1.5 text-xs text-slate-500">
                    <User className="h-4 w-4" />
                    {job.crop}
                  </span>
                </div>

                <Link to={`/jobs/${job.booking_id}`} className="block pt-1">
                  <Button size="lg" className="w-full justify-between">
                    <span>{t('operator.dayPlan.openJob')}</span>
                    <ChevronRight className="h-5 w-5" />
                  </Button>
                </Link>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
