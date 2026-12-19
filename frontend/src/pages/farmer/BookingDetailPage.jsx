import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, CalendarClock, MapPin, Tractor, User } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { API_PATHS } from '@/api/config';
import { fetchJobPhoto } from '@/api/farmer';
import { useApiQuery } from '@/hooks/useApiQuery';
import { usePermissions } from '@/hooks/usePermissions';
import { useI18n } from '@/i18n';
import { machineName, unitName, villageName } from '@/lib/names';
import { formatINR, formatIST, formatISTTime } from '@/lib/format';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { NetworkErrorState, NotFoundState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';

// Single booking detail view; renders 404 NotFoundState when row is outside the caller's "own" scope.
export function BookingDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { t, lang } = useI18n();
  const { landingPath } = usePermissions();

  const { data: booking, isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['booking', id],
    path: `${API_PATHS.bookings}/${id}`,
    refetchInterval: 8000,
  });

  const { data: photo } = useQuery({
    queryKey: ['job-photo', id],
    queryFn: () => fetchJobPhoto(id),
    enabled: Boolean(booking?.has_photo),
  });
  const [photoUrl, setPhotoUrl] = useState('');

  useEffect(() => {
    if (!booking?.has_photo || !photo) {
      setPhotoUrl('');
      return undefined;
    }
    const url = URL.createObjectURL(photo);
    setPhotoUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [booking?.has_photo, photo]);

  if (isLoading) return <PageSkeleton />;
  if (isError) {
    if (error?.status === 404) {
      return (
        <NotFoundState
          message={error.message}
          onBack={() => navigate('/bookings')}
          onHome={() => navigate(landingPath, { replace: true })}
        />
      );
    }
    return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;
  }

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div>
        <Link
          to="/bookings"
          className="mb-2 inline-flex items-center gap-1 text-xs font-medium text-emerald-700 hover:underline dark:text-emerald-400"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          {t('bookings.backToList')}
        </Link>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
            {t('bookings.detailTitle', { id: booking.id })}
          </h1>
          <StatusBadge status={booking.status} />
        </div>
      </div>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-base">
            <Tractor className="h-5 w-5 text-emerald-600" />
            {machineName(booking.machine_type_name, lang)} ({booking.machine_code}
            {booking.tractor_code ? ` + ${booking.tractor_code}` : ''})
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-3 rounded-xl bg-slate-50 p-4 dark:bg-slate-800/60">
            <div>
              <p className="text-xs text-slate-500 uppercase">{t('bookings.queue')}</p>
              <p className="text-2xl font-bold text-emerald-700 dark:text-emerald-400">#{booking.queue_no}</p>
            </div>
            <div>
              <p className="text-xs text-slate-500 uppercase">{t('bookings.jobCode')}</p>
              <p className="font-mono text-2xl font-bold tracking-widest text-slate-900 dark:text-slate-100">
                {booking.job_code || '—'}
              </p>
            </div>
          </div>

          <div className="space-y-2 text-sm text-slate-700 dark:text-slate-300">
            <p className="flex items-center gap-2">
              <CalendarClock className="h-4 w-4 text-emerald-600" />
              {formatIST(booking.start_at, lang)} — {formatISTTime(booking.end_at, lang)}
            </p>
            <p className="flex items-center gap-2">
              <MapPin className="h-4 w-4 text-slate-400" />
              {booking.field_name} ({booking.acres} {t('bookings.acres')}) •{' '}
              {villageName(booking.village_name, lang)}
            </p>
            <p className="flex items-center gap-2">
              <User className="h-4 w-4 text-slate-400" />
              {t('bookings.operator')}: {(lang === 'hi' && booking.operator_name_hi) || booking.operator_name}
            </p>
            <p className="text-xs text-slate-500">
              {formatINR(booking.rate)} / {unitName(booking.unit, lang)}
              {booking.crop ? ` • ${booking.crop}` : ''}
            </p>
          </div>
          {photoUrl && (
            <img src={photoUrl} alt={t('operator.job.photo')} className="max-h-96 w-full rounded-xl object-cover" />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
