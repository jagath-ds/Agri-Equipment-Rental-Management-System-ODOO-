import { useEffect, useRef, useState } from 'react';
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
import { endJob, pauseJob, resumeJob, startJob, uploadJobPhoto } from '@/api/operator';
import { useApiQuery } from '@/hooks/useApiQuery';
import { usePermissions } from '@/hooks/usePermissions';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { machineName, villageName } from '@/lib/names';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { FormDialog } from '@/components/shared/FormDialog';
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

  const [startMeter, setStartMeter] = useState('');
  const [endMeter, setEndMeter] = useState('');
  const [acresCovered, setAcresCovered] = useState('');
  const [currentMeter, setCurrentMeter] = useState('');
  const [jobCode, setJobCode] = useState('');
  const [photo, setPhoto] = useState(null);
  const [photoError, setPhotoError] = useState('');
  const [breakdownOpen, setBreakdownOpen] = useState(false);
  const [brokenMachine, setBrokenMachine] = useState('');
  const [issue, setIssue] = useState('');
  const [breakdownMeter, setBreakdownMeter] = useState('');
  const [breakdownError, setBreakdownError] = useState('');
  const [elapsedText, setElapsedText] = useState('00:00:00');
  const [formError, setFormError] = useState('');
  const initStartForRef = useRef(null);
  const initAcresForRef = useRef(null);
  const uploadedPhotoRef = useRef(null);

  const { data: job, isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['operator-job', id],
    path: `${API_PATHS.jobs}/${id}`,
    refetchInterval: 8000,
  });

  // Reset local form state when switching between /jobs/:id routes
  useEffect(() => {
    setStartMeter('');
    setEndMeter('');
    setAcresCovered('');
    setCurrentMeter('');
    setJobCode('');
    setPhoto(null);
    setPhotoError('');
    setBreakdownOpen(false);
    setBrokenMachine('');
    setIssue('');
    setBreakdownMeter('');
    setBreakdownError('');
    setElapsedText('00:00:00');
    setFormError('');
    initStartForRef.current = null;
    initAcresForRef.current = null;
    uploadedPhotoRef.current = null;
  }, [id]);

  // Live timer synced from server started_at timestamp (freeze at paused_at when paused)
  useEffect(() => {
    if (!job?.started_at) {
      setElapsedText('00:00:00');
      return undefined;
    }
    const formatBetween = (endMs) => {
      const sec = Math.max(0, Math.floor((endMs - new Date(job.started_at).getTime()) / 1000));
      const h = String(Math.floor(sec / 3600)).padStart(2, '0');
      const m = String(Math.floor((sec % 3600) / 60)).padStart(2, '0');
      const s = String(sec % 60).padStart(2, '0');
      return `${h}:${m}:${s}`;
    };
    if (job.status === 'paused' && job.paused_at) {
      setElapsedText(formatBetween(new Date(job.paused_at).getTime()));
      return undefined;
    }
    if (job.status !== 'in_progress') return undefined;
    setElapsedText(formatElapsed(job.started_at));
    const timer = window.setInterval(() => setElapsedText(formatElapsed(job.started_at)), 1000);
    return () => window.clearInterval(timer);
  }, [job?.started_at, job?.status, job?.paused_at]);

  useEffect(() => {
    if (!job) return;
    const isBroken = job.status === 'paused' && job.pause_reason === 'breakdown';
    if (job.acres && !isBroken && initAcresForRef.current !== job.booking_id) {
      initAcresForRef.current = job.booking_id;
      setAcresCovered(String(job.acres));
    }
    if (job.status === 'booked' && initStartForRef.current !== job.booking_id) {
      initStartForRef.current = job.booking_id;
      setStartMeter(String(job.engine_hours));
    }
  }, [job]);

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ['operator-job', id] });
    queryClient.invalidateQueries({ queryKey: ['operator-jobs'] });
    queryClient.invalidateQueries({ queryKey: ['bookings'] });
    queryClient.invalidateQueries({ queryKey: ['booking', id] });
    queryClient.invalidateQueries({ queryKey: ['job-photo', id] });
    queryClient.invalidateQueries({ queryKey: ['bills'] });
    queryClient.invalidateQueries({ queryKey: ['machines'] });
    queryClient.invalidateQueries({ queryKey: ['repairs'] });
    queryClient.invalidateQueries({ queryKey: ['notifications'] });
    queryClient.invalidateQueries({ queryKey: ['callbacks'] });
    queryClient.invalidateQueries({ queryKey: ['availability'] });
    queryClient.invalidateQueries({ queryKey: ['owner-report'] });
    queryClient.invalidateQueries({ queryKey: ['village-dues'] });
    queryClient.invalidateQueries({ queryKey: ['system-status'] });
  };

  const startMutation = useMutation({
    mutationFn: (payload) => startJob(id, payload),
    onSuccess: () => {
      setFormError('');
      invalidate();
      pushToast({ variant: 'success', title: t('operator.job.startedToast') });
    },
    onError: (err) => setFormError(err.message),
  });

  const pauseMutation = useMutation({
    mutationFn: (payload) => pauseJob(id, payload),
    onSuccess: (result) => {
      if (result.reason === 'breakdown') setAcresCovered('');
      setBreakdownOpen(false);
      setIssue('');
      setBreakdownMeter('');
      setBreakdownError('');
      setFormError('');
      setCurrentMeter('');
      invalidate();
      pushToast({ variant: 'warning', title: t('operator.job.pausedToast') });
    },
    onError: (err) => {
      if (breakdownOpen) setBreakdownError(err.message);
      else setFormError(err.message);
    },
  });

  const resumeMutation = useMutation({
    mutationFn: () => resumeJob(id, { meter_reading: Number(currentMeter) }),
    onSuccess: () => {
      setFormError('');
      setCurrentMeter('');
      invalidate();
      pushToast({ variant: 'success', title: t('operator.job.resumedToast') });
    },
    onError: (err) => setFormError(err.message),
  });

  const endMutation = useMutation({
    mutationFn: async (payload) => {
      if (photo && uploadedPhotoRef.current !== photo) {
        await uploadJobPhoto(id, photo);
        uploadedPhotoRef.current = photo;
      }
      return endJob(id, payload);
    },
    onSuccess: () => {
      setFormError('');
      setPhoto(null);
      setPhotoError('');
      uploadedPhotoRef.current = null;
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

  const minMeter = job.last_meter_reading ?? job.start_meter ?? 0;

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
            <h1 className="text-xl font-bold text-slate-900 dark:text-slate-100">{(lang === 'hi' && job.farmer_name_hi) || job.farmer_name}</h1>
            <p className="text-sm text-slate-600 dark:text-slate-400">
              {villageName(job.village_name, lang)} • {job.field_name} ({job.acres}{' '}
              {t('operator.dayPlan.acres')})
            </p>
          </div>
          <StatusBadge status={job.status} />
        </div>
        <p className="mt-1 inline-flex items-center gap-1.5 text-sm font-medium text-slate-700 dark:text-slate-300">
          <Tractor className="h-4 w-4 text-emerald-600" />
          {machineName(job.machine_type, lang)} ({job.machine_code}
          {job.tractor_code ? ` + ${job.tractor_code}` : ''})
        </p>
      </div>

      {formError && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-900 dark:bg-red-950/60 dark:text-red-300">
          {formError}
        </div>
      )}

      {job.blocked_by && job.status !== 'done' && (
        <div
          role="alert"
          className="flex gap-3 rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-900 dark:border-red-900 dark:bg-red-950/60 dark:text-red-200"
        >
          <AlertTriangle className="h-5 w-5 shrink-0" />
          <div>
            <p className="font-bold">{t('operator.job.blockedTitle', { machine: job.blocked_by })}</p>
            <p className="mt-0.5">{t(job.status === 'booked' ? 'operator.job.blockedStart' : 'operator.job.blockedResume')}</p>
          </div>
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
                  step="0.01"
                  value={startMeter}
                  onChange={(e) => setStartMeter(e.target.value)}
                />
              </div>
              <Button
                size="lg"
                className="h-14 w-full text-base font-bold"
                disabled={startMutation.isPending || startMeter === '' || Boolean(job.blocked_by)}
                onClick={() => startMutation.mutate({ meter_reading: Number(startMeter) })}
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
                <div>
                  <label htmlFor="current-meter" className="mb-1 flex items-center justify-between text-xs font-medium">
                    <span>{t('operator.job.currentMeter')}</span>
                    <span className="text-slate-600 dark:text-slate-400">
                      {t('operator.job.lastMeter')}: <strong>{minMeter}</strong>
                    </span>
                  </label>
                  <Input
                    id="current-meter"
                    className="h-12 text-base font-semibold"
                    type="number"
                    step="0.01"
                    min={minMeter}
                    placeholder={String(minMeter)}
                    value={currentMeter}
                    onChange={(e) => setCurrentMeter(e.target.value)}
                  />
                  <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">{t('operator.job.currentMeterHint')}</p>
                </div>
                {job.status === 'in_progress' ? (
                  <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                    <Button
                      variant="warning"
                      size="lg"
                      className="h-14 w-full"
                      disabled={pauseMutation.isPending || currentMeter === ''}
                      onClick={() => pauseMutation.mutate({ reason: 'stuck', meter_reading: Number(currentMeter) })}
                    >
                      <Pause className="h-5 w-5" />
                      {t('operator.job.pauseStuck')}
                    </Button>
                    <Button
                      variant="danger"
                      size="lg"
                      className="h-14 w-full"
                      disabled={pauseMutation.isPending || currentMeter === ''}
                      onClick={() => {
                        setBrokenMachine(job.tractor_id ? '' : String(job.machine_id));
                        setBreakdownMeter(currentMeter);
                        setBreakdownError('');
                        setBreakdownOpen(true);
                      }}
                    >
                      <AlertTriangle className="h-5 w-5" />
                      {t('operator.job.pauseBreakdown')}
                    </Button>
                  </div>
                ) : (
                  <Button
                    size="lg"
                    className="h-14 w-full text-base font-bold"
                    disabled={resumeMutation.isPending || currentMeter === '' || Boolean(job.blocked_by)}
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
                      meter_reading: Number(endMeter),
                      actual_acres: Number(acresCovered),
                      confirmation_code: jobCode,
                    });
                  }}
                >
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="mb-1 block text-xs font-medium">{t('operator.job.endMeter')}</label>
                      <Input
                        className="h-12 text-base font-semibold"
                        type="number"
                        step="0.01"
                        min={minMeter}
                        placeholder={String(minMeter)}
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
                        step="0.01"
                        min={job.billing_unit === 'acre' && job.pause_reason !== 'breakdown' ? 0.01 : 0}
                        max={job.acres}
                        value={acresCovered}
                        onChange={(e) => setAcresCovered(e.target.value)}
                        required
                      />
                    </div>
                  </div>

                  <div>
                    <p className="text-xs text-slate-600 dark:text-slate-400">
                      {t('operator.job.meterStart')}: <strong>{job.start_meter}</strong> •{' '}
                      {t('operator.job.lastMeter')}: <strong>{minMeter}</strong> •{' '}
                      {t('operator.job.stuckTotal')}: <strong>{job.stuck_minutes || 0}</strong>
                    </p>
                  </div>

                  {/* Camera / Photo capture */}
                  <div>
                    <label className="mb-1 block text-xs font-medium">{t('operator.job.photo')}</label>
                    <div className="flex items-center gap-2">
                      <label className="flex h-12 min-w-0 flex-1 cursor-pointer items-center justify-center gap-2 rounded-xl border-2 border-dashed border-slate-300 px-3 text-sm font-medium text-slate-700 hover:border-emerald-500 dark:border-slate-700 dark:text-slate-300">
                        <Camera className="h-5 w-5 shrink-0 text-emerald-600" />
                        <span className="truncate">
                          {photo ? `${t('operator.job.photoPicked')} ${photo.name}` : t('operator.job.photo')}
                        </span>
                        <input
                          type="file"
                          accept="image/jpeg,image/png,image/webp"
                          capture="environment"
                          className="hidden"
                          onChange={(e) => {
                            const file = e.target.files?.[0];
                            e.target.value = '';
                            if (!file) return;
                            const allowed = ['image/jpeg', 'image/png', 'image/webp'];
                            if (!allowed.includes(file.type)) {
                              setPhotoError('Use a JPG, PNG, or WEBP photo.');
                              return;
                            }
                            if (file.size > 10 * 1024 * 1024) {
                              setPhotoError('Photo must be 10 MB or smaller.');
                              return;
                            }
                            setPhotoError('');
                            uploadedPhotoRef.current = null;
                            setPhoto(file);
                          }}
                        />
                      </label>
                      {photo && (
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          onClick={() => {
                            setPhoto(null);
                            setPhotoError('');
                            uploadedPhotoRef.current = null;
                          }}
                        >
                          {t('dialog.cancel')}
                        </Button>
                      )}
                    </div>
                    {photoError && <p className="mt-1 text-xs text-red-700 dark:text-red-400">{photoError}</p>}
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

      <FormDialog
        open={breakdownOpen}
        title={t('operator.breakdown.title')}
        description={t('operator.breakdown.subtitle')}
        onClose={() => {
          setBreakdownOpen(false);
          setBreakdownError('');
        }}
        submitLabel={t('operator.breakdown.submitBtn')}
        submitting={pauseMutation.isPending}
        onSubmit={() =>
          pauseMutation.mutate({
            reason: 'breakdown',
            machine_id: Number(brokenMachine),
            meter_reading: Number(breakdownMeter),
            issue: issue.trim(),
          })
        }
      >
        {breakdownError && <p className="text-sm text-red-700 dark:text-red-400">{breakdownError}</p>}
        <div>
          <label htmlFor="breakdown-meter" className="mb-1.5 block text-sm font-medium">
            {t('operator.job.currentMeter')}
          </label>
          <Input
            id="breakdown-meter"
            className="h-12 text-base font-semibold"
            type="number"
            step="0.01"
            min={minMeter}
            placeholder={String(minMeter)}
            value={breakdownMeter}
            onChange={(e) => setBreakdownMeter(e.target.value)}
            required
          />
        </div>
        <div>
          <label htmlFor="broken-machine" className="mb-1.5 block text-sm font-medium">
            {t('operator.breakdown.machine')}
          </label>
          <select
            id="broken-machine"
            value={brokenMachine}
            onChange={(e) => setBrokenMachine(e.target.value)}
            className="focus-ring h-12 w-full rounded-xl border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
            required
          >
            <option value="">{t('operator.breakdown.choose')}</option>
            <option value={job.machine_id}>{job.machine_code}</option>
            {job.tractor_id && <option value={job.tractor_id}>{job.tractor_code}</option>}
          </select>
        </div>
        <div>
          <label htmlFor="breakdown-issue" className="mb-1.5 block text-sm font-medium">
            {t('operator.breakdown.issue')}
          </label>
          <Input
            id="breakdown-issue"
            className="h-12 text-base"
            value={issue}
            onChange={(e) => setIssue(e.target.value)}
            placeholder={t('operator.breakdown.issuePlaceholder')}
            required
          />
        </div>
      </FormDialog>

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
