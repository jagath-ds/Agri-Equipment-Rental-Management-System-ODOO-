import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import {
  AlertTriangle,
  ArrowLeft,
  Camera,
  CheckCircle2,
  Clock,
  Pause,
  Play,
  Square,
  Tractor,
} from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { endJob, pauseJob, resumeJob, startJob } from '@/api/operator';
import { useApiQuery } from '@/hooks/useApiQuery';
import { usePermissions } from '@/hooks/usePermissions';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { NetworkErrorState, NotFoundState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

function formatElapsed(startedAtIso) {
  if (!startedAtIso) return '00:00:00';
  const sec = Math.max(0, Math.floor((Date.now() - new Date(startedAtIso).getTime()) / 1000));
  const h = String(Math.floor(sec / 3600)).padStart(2, '0');
  const m = String(Math.floor((sec % 3600) / 60)).padStart(2, '0');
  const s = String(sec % 60).padStart(2, '0');
  return `${h}:${m}:${s}`;
}

// Mobile-first Operator Job lifecycle screen (Start -> Pause -> Resume -> End with meter, photo, 4-digit code).
export function JobScreenPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();
  const { landingPath } = usePermissions();

  const [startMeter, setStartMeter] = useState('120.0');
  const [endMeter, setEndMeter] = useState('');
  const [acresCovered, setAcresCovered] = useState('');
  const [stuckMins, setStuckMins] = useState('0');
  const [jobCode, setJobCode] = useState('');
  const [photoName, setPhotoName] = useState('');
  const [elapsedText, setElapsedText] = useState('00:00:00');
  const [formError, setFormError] = useState('');

  const { data: job, isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['operator-job', id],
    path: `${API_PATHS.jobs}/${id}`,
  });

  // Live timer synced from server started_at timestamp
  useEffect(() => {
    if (!job?.started_at || job.status !== 'in_progress') return undefined;
    setElapsedText(formatElapsed(job.started_at));
    const timer = window.setInterval(() => setElapsedText(formatElapsed(job.started_at)), 1000);
    return () => window.clearInterval(timer);
  }, [job?.started_at, job?.status]);

  useEffect(() => {
    if (job) {
      if (!acresCovered && job.acres) setAcresCovered(String(job.acres));
      if (!endMeter && job.start_meter !== null && job.start_meter !== undefined) {
        setEndMeter(String(job.start_meter));
      }
      if (job.stuck_minutes !== undefined) setStuckMins(String(job.stuck_minutes));
    }
  }, [job]);

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ['operator-job', id] });
    queryClient.invalidateQueries({ queryKey: ['operator-jobs'] });
    queryClient.invalidateQueries({ queryKey: ['bookings'] });
    queryClient.invalidateQueries({ queryKey: ['bills'] });
    queryClient.invalidateQueries({ queryKey: ['machines'] });
  };

  const startMutation = useMutation({
    mutationFn: (payload) => startJob(id, payload),
    onSuccess: () => {
      invalidate();
      pushToast({ variant: 'success', title: t('operator.job.startedToast') });
    },
    onError: (err) => setFormError(err.message),
  });

  const pauseMutation = useMutation({
    mutationFn: (reason) => pauseJob(id, { reason }),
    onSuccess: () => {
      invalidate();
      pushToast({ variant: 'warning', title: t('operator.job.pausedToast') });
    },
    onError: (err) => setFormError(err.message),
  });

  const resumeMutation = useMutation({
    mutationFn: () => resumeJob(id),
    onSuccess: () => {
      invalidate();
      pushToast({ variant: 'success', title: t('operator.job.resumedToast') });
    },
    onError: (err) => setFormError(err.message),
  });

  const endMutation = useMutation({
    mutationFn: (payload) => endJob(id, payload),
    onSuccess: () => {
      setFormError('');
      invalidate();
      pushToast({ variant: 'success', title: t('operator.job.endedToast'), duration: 6000 });
    },
    onError: (err) => setFormError(err.message),
  });

  if (isLoading) return <PageSkeleton />;
  if (isError) {
    if (error?.status === 404) {
      return (
        <NotFoundState
          message={error.message}
          onBack={() => navigate('/jobs')}
          onHome={() => navigate(landingPath, { replace: true })}
        />
      );
    }
    return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;
  }

  return (
    <div className="mx-auto max-w-xl space-y-5">
      <div>
        <Link
          to="/jobs"
          className="mb-2 inline-flex items-center gap-1 text-sm font-medium text-emerald-700 hover:underline dark:text-emerald-400"
        >
          <ArrowLeft className="h-4 w-4" />
          {t('operator.job.back')}
        </Link>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h1 className="text-xl font-bold text-slate-900 dark:text-slate-100">{job.farmer_name}</h1>
            <p className="text-sm text-slate-600 dark:text-slate-400">
              {lang === 'hi' ? job.village_name_hi : job.village_name} • {job.field_name} ({job.acres}{' '}
              {t('operator.dayPlan.acres')})
            </p>
          </div>
          <StatusBadge status={job.status} />
        </div>
        <p className="mt-1 inline-flex items-center gap-1.5 text-sm font-medium text-slate-700 dark:text-slate-300">
          <Tractor className="h-4 w-4 text-emerald-600" />
          {lang === 'hi' ? job.machine_type_name_hi : job.machine_type_name} ({job.machine_code}
          {job.tractor_code ? ` + ${job.tractor_code}` : ''})
        </p>
      </div>

      {formError && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-900 dark:bg-red-950/60 dark:text-red-300">
          {formError}
        </div>
      )}

      {/* START step */}
      {job.status === 'booked' && (
        <ActionGuard module="jobs" action="update">
          <Card>
            <CardHeader className="pb-2">
              <CardTitle>{t('operator.job.startTitle')}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <label className="mb-1.5 block text-sm font-medium">{t('operator.job.startMeter')}</label>
                <Input
                  className="h-14 rounded-xl text-lg font-bold"
                  type="number"
                  step="0.1"
                  value={startMeter}
                  onChange={(e) => setStartMeter(e.target.value)}
                />
              </div>
              <Button
                size="lg"
                className="h-14 w-full text-base font-bold"
                disabled={startMutation.isPending}
                onClick={() => startMutation.mutate({ start_meter: Number(startMeter) })}
              >
                <Play className="h-5 w-5" />
                {t('operator.job.startBtn')}
              </Button>
            </CardContent>
          </Card>
        </ActionGuard>
      )}

      {/* RUNNING / PAUSED timer + controls */}
      {(job.status === 'in_progress' || job.status === 'paused') && (
        <>
          <Card
            className={
              job.status === 'paused'
                ? 'border-amber-300 bg-amber-50/70 dark:border-amber-800 dark:bg-amber-950/40'
                : 'border-emerald-300 bg-emerald-50/70 dark:border-emerald-800 dark:bg-emerald-950/40'
            }
          >
            <CardContent className="space-y-4 p-5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-sm font-bold">
                  <Clock className="h-5 w-5" />
                  {job.status === 'paused' ? t('operator.job.paused') : t('operator.job.running')}
                </div>
                <span className="font-mono text-2xl font-bold tracking-wider">{elapsedText}</span>
              </div>

              <ActionGuard module="jobs" action="update">
                {job.status === 'in_progress' ? (
                  <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                    <Button
                      variant="warning"
                      size="lg"
                      className="h-14 w-full"
                      disabled={pauseMutation.isPending}
                      onClick={() => pauseMutation.mutate('stuck')}
                    >
                      <Pause className="h-5 w-5" />
                      {t('operator.job.pauseStuck')}
                    </Button>
                    <Button
                      variant="danger"
                      size="lg"
                      className="h-14 w-full"
                      disabled={pauseMutation.isPending}
                      onClick={() => pauseMutation.mutate('breakdown')}
                    >
                      <AlertTriangle className="h-5 w-5" />
                      {t('operator.job.pauseBreakdown')}
                    </Button>
                  </div>
                ) : (
                  <Button
                    size="lg"
                    className="h-14 w-full text-base font-bold"
                    disabled={resumeMutation.isPending}
                    onClick={() => resumeMutation.mutate()}
                  >
                    <Play className="h-5 w-5" />
                    {t('operator.job.resumeBtn')}
                  </Button>
                )}
              </ActionGuard>
            </CardContent>
          </Card>

          {/* END JOB form */}
          <ActionGuard module="jobs" action="update">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle>{t('operator.job.endTitle')}</CardTitle>
              </CardHeader>
              <CardContent>
                <form
                  className="space-y-4"
                  onSubmit={(e) => {
                    e.preventDefault();
                    setFormError('');
                    endMutation.mutate({
                      end_meter: Number(endMeter),
                      acres_covered: Number(acresCovered),
                      stuck_minutes: Number(stuckMins || 0),
                      job_code: jobCode,
                      photo_name: photoName || undefined,
                    });
                  }}
                >
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="mb-1 block text-xs font-medium">{t('operator.job.endMeter')}</label>
                      <Input
                        className="h-12 text-base font-semibold"
                        type="number"
                        step="0.1"
                        value={endMeter}
                        onChange={(e) => setEndMeter(e.target.value)}
                        required
                      />
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-medium">{t('operator.job.acresCovered')}</label>
                      <Input
                        className="h-12 text-base font-semibold"
                        type="number"
                        step="0.1"
                        value={acresCovered}
                        onChange={(e) => setAcresCovered(e.target.value)}
                        required
                      />
                    </div>
                  </div>

                  <div>
                    <label className="mb-1 block text-xs font-medium">{t('operator.job.stuckMins')}</label>
                    <Input
                      className="h-12 text-base"
                      type="number"
                      min="0"
                      value={stuckMins}
                      onChange={(e) => setStuckMins(e.target.value)}
                    />
                  </div>

                  {/* Camera / Photo capture */}
                  <div>
                    <label className="mb-1 block text-xs font-medium">{t('operator.job.photo')}</label>
                    <label className="flex h-12 cursor-pointer items-center justify-center gap-2 rounded-xl border-2 border-dashed border-slate-300 text-sm font-medium text-slate-700 hover:border-emerald-500 dark:border-slate-700 dark:text-slate-300">
                      <Camera className="h-5 w-5 text-emerald-600" />
                      <span>{photoName ? `${t('operator.job.photoPicked')} ${photoName}` : t('operator.job.photo')}</span>
                      <input
                        type="file"
                        accept="image/*"
                        capture="environment"
                        className="hidden"
                        onChange={(e) => {
                          const file = e.target.files?.[0];
                          if (file) setPhotoName(file.name);
                        }}
                      />
                    </label>
                  </div>

                  <div>
                    <label className="mb-1 block text-xs font-medium">{t('operator.job.jobCode')}</label>
                    <Input
                      className="h-14 text-center font-mono text-2xl font-bold tracking-[0.4em]"
                      type="text"
                      inputMode="numeric"
                      maxLength={4}
                      value={jobCode}
                      onChange={(e) => setJobCode(e.target.value.replace(/\D/g, ''))}
                      placeholder={t('operator.job.jobCodePlaceholder')}
                      required
                    />
                  </div>

                  <Button
                    type="submit"
                    size="lg"
                    className="h-14 w-full text-base font-bold"
                    disabled={endMutation.isPending || jobCode.length < 4}
                  >
                    <Square className="h-5 w-5" />
                    {t('operator.job.endBtn')}
                  </Button>
                </form>
              </CardContent>
            </Card>
          </ActionGuard>
        </>
      )}

      {/* DONE summary (no prices exposed) */}
      {job.status === 'done' && (
        <Card className="border-emerald-300 bg-emerald-50/70 dark:border-emerald-800 dark:bg-emerald-950/40">
          <CardContent className="space-y-3 p-5">
            <div className="flex items-center gap-2 text-emerald-800 dark:text-emerald-300">
              <CheckCircle2 className="h-6 w-6 shrink-0" />
              <p className="text-sm font-semibold">{t('operator.job.doneBanner')}</p>
            </div>
            <div className="grid grid-cols-3 gap-2 rounded-xl bg-white/80 p-3 text-xs dark:bg-slate-900/60">
              <div><p className="text-slate-500">{t('operator.job.meterStart')}</p><p className="font-bold">{job.start_meter ?? '—'}</p></div>
              <div><p className="text-slate-500">{t('operator.job.meterEnd')}</p><p className="font-bold">{job.end_meter ?? '—'}</p></div>
              <div><p className="text-slate-500">{t('operator.job.stuckTotal')}</p><p className="font-bold">{job.stuck_minutes || 0} min</p></div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
