import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, CalendarClock, Loader2 } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { createBooking } from '@/api/farmer';
import { useApiQuery } from '@/hooks/useApiQuery';
import { ME_QUERY_KEY, useMe } from '@/hooks/useMe';
import { usePermissions } from '@/hooks/usePermissions';
import { useTimeCheck } from '@/hooks/useTimeCheck';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { machineName, machineSlug, unitName, villageName } from '@/lib/names';
import { formatINR, istDay } from '@/lib/format';
import { ConflictBanner, NetworkErrorState } from '@/components/feedback/ErrorState';
import { SmsLanguageChoice } from '@/components/shared/SmsLanguageChoice';
import { TimeChooser } from '@/components/shared/TimeChooser';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

const CROPS = [
  { value: 'Wheat', label_hi: 'गेहूँ (Wheat)' },
  { value: 'Soybean', label_hi: 'सोयाबीन (Soybean)' },
  { value: 'Gram', label_hi: 'चना (Gram)' },
  { value: 'Potato', label_hi: 'आलू (Potato)' },
  { value: 'Garlic', label_hi: 'लहसुन (Garlic)' },
  { value: 'Onion', label_hi: 'प्याज (Onion)' },
  { value: 'Maize', label_hi: 'मक्का (Maize)' },
];

// Mobile-first booking wizard letting farmers pick machine type, saved field, crop, date, and API free slot.
export function BookMachinePage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();
  const { can, isAllScope } = usePermissions();
  const allScope = isAllScope('bookings');

  const initialMachineParam = searchParams.get('type') || '';
  const callbackIdParam = searchParams.get('callback_id') || '';
  const farmerIdParam = searchParams.get('farmer_id') || '';
  const phoneParam = searchParams.get('phone') || '';

  const [selectedFarmerId, setSelectedFarmerId] = useState(farmerIdParam);
  const [machineTypeId, setMachineTypeId] = useState('');
  const [fieldId, setFieldId] = useState('');
  const [crop, setCrop] = useState('Wheat');
  const [when, setWhen] = useState({ date: istDay(), start: '', end: '' });
  const [conflictError, setConflictError] = useState(null);
  const [chosenLang, setChosenLang] = useState(null);
  const { data: me } = useMe();

  const { data: farmers = [] } = useApiQuery({
    queryKey: ['farmers'],
    path: API_PATHS.farmers,
    enabled: allScope && can('farmers', 'read') && isAllScope('farmers'),
  });

  const savedLang = allScope
    ? farmers.find((f) => String(f.id) === selectedFarmerId)?.preferred_lang
    : me?.user?.preferred_lang;
  const smsLang = chosenLang || savedLang;

  useEffect(() => {
    if (!allScope || !farmers.length || selectedFarmerId) return;
    if (phoneParam) {
      const match = farmers.find((f) => f.phone === phoneParam);
      if (match) setSelectedFarmerId(String(match.id));
    }
  }, [allScope, farmers, phoneParam, selectedFarmerId]);

  const { data: allTypes = [], isLoading: mtLoading, isError: mtError, error: mtErr, refetch: refetchMt } =
    useApiQuery({ queryKey: ['machine-types'], path: API_PATHS.machineTypes, staleTime: 5 * 60 * 1000 });

  const machineTypes = useMemo(() => allTypes.filter((m) => !m.is_small_tool), [allTypes]);
  const { data: allFields = [], isLoading: fieldsLoading } = useApiQuery({
    queryKey: ['fields'],
    path: API_PATHS.fields,
  });

  useEffect(() => {
    if (machineTypes.length && !machineTypeId) {
      const match = initialMachineParam
        ? machineTypes.find((m) => machineSlug(m.name) === initialMachineParam)
        : null;
      setMachineTypeId(String(match?.id || machineTypes[0].id));
    }
  }, [machineTypes, machineTypeId, initialMachineParam]);

  const fields = useMemo(
    () => (allScope ? allFields.filter((f) => String(f.farmer_id) === selectedFarmerId) : allFields),
    [allFields, allScope, selectedFarmerId]
  );

  useEffect(() => {
    if (!fields.some((f) => String(f.id) === fieldId)) {
      setFieldId(fields.length ? String(fields[0].id) : '');
    }
  }, [fields, fieldId]);

  const time = useTimeCheck({ machineTypeId, fieldId, value: when });

  const bookMutation = useMutation({
    mutationFn: createBooking,
    onSuccess: (booking) => {
      queryClient.invalidateQueries({ queryKey: ['bookings'] });
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      queryClient.invalidateQueries({ queryKey: ['availability'] });
      queryClient.invalidateQueries({ queryKey: ['farmers'] });
      queryClient.invalidateQueries({ queryKey: ME_QUERY_KEY });
      if (callbackIdParam) {
        queryClient.invalidateQueries({ queryKey: ['callbacks'] });
      }
      pushToast({
        variant: 'success',
        title: t('book.successTitle'),
        description: t('book.successDesc', { queue: booking.queue_no, code: booking.job_code }),
        duration: 6000,
      });
      navigate('/bookings', { replace: true });
    },
    onError: (err) => {
      queryClient.invalidateQueries({ queryKey: ['availability'] });
      if (err.status === 409) {
        setConflictError(err);
      } else if (err.status !== 403) {
        pushToast({ variant: 'error', title: err.message });
      }
    },
  });

  const changeTime = (next) => {
    setWhen(next);
    setConflictError(null);
  };

  const handleConfirm = () => {
    if (!time.isFree) return;
    setConflictError(null);
    bookMutation.mutate({
      ...(allScope && selectedFarmerId ? { farmer_id: Number(selectedFarmerId) } : {}),
      ...(callbackIdParam ? { callback_id: Number(callbackIdParam) } : {}),
      machine_type_id: Number(machineTypeId),
      field_id: Number(fieldId),
      crop,
      start_at: time.startAt,
      end_at: time.endAt,
      ...(smsLang ? { preferred_lang: smsLang } : {}),
    });
  };

  if (mtLoading || fieldsLoading) return <PageSkeleton />;
  if (mtError) return <NetworkErrorState message={mtErr?.message} onRetry={() => refetchMt()} />;

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <Link
            to="/bookings"
            className="mb-1 inline-flex items-center gap-1 text-xs font-medium text-emerald-700 hover:underline dark:text-emerald-400"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            {t('book.backToBookings')}
          </Link>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">{t('book.title')}</h1>
          <p className="mt-0.5 text-sm text-slate-600 dark:text-slate-400">{t('book.subtitle')}</p>
        </div>
      </div>

      {conflictError && (
        <ConflictBanner
          error={conflictError}
          onDismiss={() => setConflictError(null)}
          onSelectSlot={(slot) =>
            changeTime({
              date: slot.start_at.slice(0, 10),
              start: slot.start_at.slice(11, 16),
              end: slot.end_at.slice(11, 16),
            })
          }
        />
      )}

      {allScope && (
        <Card className="border-emerald-200 bg-emerald-50/40 dark:border-emerald-900 dark:bg-emerald-950/20">
          <CardContent className="flex flex-wrap items-end justify-between gap-3 p-4">
            <div className="min-w-[220px] flex-1">
              <label className="mb-1 block text-xs font-semibold tracking-wider text-emerald-800 uppercase dark:text-emerald-300">
                {lang === 'hi' ? 'किसान चुनें' : 'Booking For Farmer'}
                {callbackIdParam ? ` (Callback #${callbackIdParam})` : ''}
              </label>
              <select
                value={selectedFarmerId}
                onChange={(e) => {
                  setSelectedFarmerId(e.target.value);
                  setChosenLang(null);
                }}
                className="focus-ring h-11 w-full rounded-xl border border-emerald-300 bg-white px-3 text-sm text-slate-900 dark:border-emerald-800 dark:bg-slate-900 dark:text-slate-100"
              >
                <option value="">{t('book.chooseFarmer')}</option>
                {farmers.map((f) => (
                  <option key={f.id} value={f.id}>
                    {lang === 'hi' ? f.name_hi || f.name : f.name} — {f.phone} ({villageName(f.village_name, lang)})
                  </option>
                ))}
              </select>
            </div>
            <Link to={`/farmers?new=1&phone=${phoneParam}&callback_id=${callbackIdParam}`}>
              <Button variant="outline" size="md">
                {lang === 'hi' ? 'नया किसान जोड़ें' : '+ Quick New Farmer'}
              </Button>
            </Link>
          </CardContent>
        </Card>
      )}

      {/* Step 1: Machine type */}
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-base">{t('book.machineType')}</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
          {machineTypes.map((mt) => {
            const active = String(mt.id) === machineTypeId;
            return (
              <button
                key={mt.id}
                type="button"
                onClick={() => {
                  setMachineTypeId(String(mt.id));
                  setConflictError(null);
                }}
                className={`flex min-h-16 cursor-pointer items-center justify-between gap-2 rounded-xl border p-3.5 text-left transition ${
                  active
                    ? 'border-emerald-600 bg-emerald-50 ring-2 ring-emerald-500/20 dark:bg-emerald-950/60'
                    : 'border-slate-200 hover:border-slate-300 dark:border-slate-700 dark:hover:border-slate-600'
                }`}
              >
                <div className="min-w-0">
                  <p className="font-semibold text-slate-900 dark:text-slate-100">
                    {machineName(mt.name, lang)}
                  </p>
                  {mt.needs_tractor && (
                    <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{t('book.needsTractor')}</p>
                  )}
                </div>
                <Badge variant={active ? 'emerald' : 'outline'}>
                  {formatINR(mt.rate)} / {unitName(mt.unit, lang)}
                </Badge>
              </button>
            );
          })}
        </CardContent>
      </Card>

      {/* Step 2: Field, crop, date */}
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-base">{t('book.fieldAndCrop')}</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
              {t('book.selectField')}
            </label>
            {allScope && !selectedFarmerId ? (
              <div className="rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-xs text-amber-900 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-200">
                {t('book.chooseFarmer')}
              </div>
            ) : fields.length === 0 ? (
              <div className="rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-xs text-amber-900 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-200">
                {t('book.noFieldsHint')}{' '}
                <Link to="/fields" className="font-semibold underline">
                  {t('book.addFieldLink')}
                </Link>
              </div>
            ) : (
              <select
                value={fieldId}
                onChange={(e) => {
                  setFieldId(e.target.value);
                  setConflictError(null);
                }}
                className="focus-ring h-12 w-full rounded-xl border border-slate-300 bg-white px-3 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
              >
                {fields.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.name} ({f.acres} {t('bookings.acres')})
                  </option>
                ))}
              </select>
            )}
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
              {t('book.crop')}
            </label>
            <select
              value={crop}
              onChange={(e) => setCrop(e.target.value)}
              className="focus-ring h-12 w-full rounded-xl border border-slate-300 bg-white px-3 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
            >
              {CROPS.map((c) => (
                <option key={c.value} value={c.value}>
                  {lang === 'hi' ? c.label_hi : c.value}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
              {t('book.date')}
            </label>
            <Input
              className="h-12 rounded-xl"
              type="date"
              min={istDay()}
              value={when.date}
              onChange={(e) => changeTime({ ...when, date: e.target.value })}
            />
          </div>
        </CardContent>
      </Card>

      {/* Step 3: Free slots from API */}
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-base">
            <CalendarClock className="h-5 w-5 text-emerald-600" />
            {t('book.freeSlots')}
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {fieldId ? (
            <TimeChooser value={when} onChange={changeTime} time={time} />
          ) : (
            <p className="text-sm text-slate-500">{t('book.noFieldsHint')}</p>
          )}

          {smsLang && (
            <div className="border-t border-slate-100 pt-4 dark:border-slate-800">
              <SmsLanguageChoice
                value={smsLang}
                onChange={setChosenLang}
                hint={t(allScope ? 'smsLanguage.hintStaff' : 'smsLanguage.hintFarmer')}
              />
            </div>
          )}

          <div className="pt-2">
            <Button
              size="lg"
              className="w-full"
              disabled={!time.isFree || bookMutation.isPending}
              onClick={handleConfirm}
            >
              {bookMutation.isPending && <Loader2 className="h-5 w-5 animate-spin" />}
              {bookMutation.isPending ? t('book.confirming') : t('book.confirmBooking')}
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
