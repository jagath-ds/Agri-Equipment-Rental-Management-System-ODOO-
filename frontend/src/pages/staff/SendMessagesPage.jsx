import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Loader2, Send } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { sendTargetedMessage } from '@/api/staff';
import { useApiQuery } from '@/hooks/useApiQuery';
import { usePermissions } from '@/hooks/usePermissions';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { villageName } from '@/lib/names';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';

const NEEDS_BOOKING = ['rain', 'repair'];

const TEMPLATES = {
  confirm: {
    hi: 'आपकी बुकिंग पक्की है। कृपया समय पर खेत पर रहें।',
    en: 'Your machine booking is confirmed. Please be ready at your field on time.',
  },
  conflict: {
    hi: 'माफ़ करें, उस समय मशीन खाली नहीं है। नया समय चुनें या कॉल करें।',
    en: 'Sorry, the selected slot is busy. Please pick a new slot in the app or call the desk.',
  },
  rain: {
    hi: 'बारिश हो सकती है। बुकिंग के लिए जवाब दें KEEP / NEW / CANCEL',
    en: 'Rain is expected in your village. Please choose Keep / Reschedule / Cancel for your booking.',
  },
  repair: {
    hi: 'मशीन मरम्मत में है। जवाब दें KEEP / NEW / CANCEL',
    en: 'The assigned machine is under repair. Your slot may change — please choose an option in the app.',
  },
  reminder: {
    hi: 'आपका बिल बकाया है। कृपया नकद या UPI से भुगतान करें।',
    en: 'You have an unpaid balance in your khata. Please pay via Cash or UPI.',
  },
  custom: {
    hi: '',
    en: '',
  },
};

// Dedicated Staff screen to compose and send targeted Hindi + English notifications & SMS messages.
export function SendMessagesPage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();
  const { can, isAllScope } = usePermissions();

  const [targetType, setTargetType] = useState('farmer');
  const [farmerId, setFarmerId] = useState('');
  const [villageId, setVillageId] = useState('');
  const [bookingId, setBookingId] = useState('');
  const [msgType, setMsgType] = useState('confirm');
  const [textHi, setTextHi] = useState(TEMPLATES.confirm.hi);
  const [textEn, setTextEn] = useState(TEMPLATES.confirm.en);

  const { data: farmers = [] } = useApiQuery({
    queryKey: ['farmers'],
    path: API_PATHS.farmers,
    enabled: can('farmers', 'read') && isAllScope('farmers'),
  });
  const { data: villages = [] } = useApiQuery({ queryKey: ['villages'], path: API_PATHS.villages, staleTime: 5 * 60 * 1000 });
  const { data: bookings = [] } = useApiQuery({
    queryKey: ['bookings'],
    path: API_PATHS.bookings,
    enabled: can('bookings', 'read') && isAllScope('bookings'),
  });

  const sendMutation = useMutation({
    mutationFn: sendTargetedMessage,
    onSuccess: (res) => {
      ['notifications', 'sms-messages', 'bookings', 'rain-status', 'audit-logs'].forEach((key) =>
        queryClient.invalidateQueries({ queryKey: [key] })
      );
      pushToast({ variant: 'success', title: t('staff.messages.sentToast', { count: res.sent_count }) });
      setFarmerId('');
      setVillageId('');
      setBookingId('');
      if (msgType === 'custom') {
        setTextHi('');
        setTextEn('');
      }
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const handleTypeChange = (nextType) => {
    setMsgType(nextType);
    if (TEMPLATES[nextType]) {
      setTextHi(TEMPLATES[nextType].hi);
      setTextEn(TEMPLATES[nextType].en);
    }
  };

  const handleSend = (e) => {
    e.preventDefault();
    if (!textHi.trim() || !textEn.trim()) return;
    sendMutation.mutate({
      target_type: targetType,
      farmer_id: targetType === 'farmer' ? Number(farmerId) : undefined,
      village_id: targetType === 'village' ? Number(villageId) : undefined,
      booking_id: targetType === 'booking' ? Number(bookingId) : undefined,
      type: msgType,
      text_hi: textHi.trim(),
      text_en: textEn.trim(),
    });
  };

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
          <Send className="h-6 w-6 text-emerald-600" />
          {t('staff.messages.title')}
        </h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('staff.messages.subtitle')}</p>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <form onSubmit={handleSend} className="space-y-4 lg:col-span-7">
          <Card>
            <CardContent className="space-y-4 p-5">
              <div>
                <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                  {t('staff.messages.recipientType')}
                </label>
                <div className="grid grid-cols-3 gap-2">
                  {[
                    { key: 'farmer', label: t('staff.messages.targetFarmer') },
                    { key: 'village', label: t('staff.messages.targetVillage') },
                    { key: 'booking', label: t('staff.messages.targetBooking') },
                  ].map((opt) => (
                    <button
                      key={opt.key}
                      type="button"
                      onClick={() => {
                        setTargetType(opt.key);
                        if (opt.key !== 'booking' && NEEDS_BOOKING.includes(msgType)) handleTypeChange('custom');
                      }}
                      className={`cursor-pointer rounded-xl border px-2 py-2 text-xs font-semibold transition ${
                        targetType === opt.key
                          ? 'border-emerald-600 bg-emerald-50 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300'
                          : 'border-slate-200 dark:border-slate-700'
                      }`}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>

              {targetType === 'farmer' && (
                <select
                  value={farmerId}
                required
                  onChange={(e) => setFarmerId(e.target.value)}
                  className="focus-ring h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
                >
                  <option value="">—</option>
                {farmers.map((f) => (
                    <option key={f.id} value={f.id}>
                      {lang === 'hi' ? f.name_hi || f.name : f.name} — {f.phone} ({villageName(f.village_name, lang)})
                    </option>
                  ))}
                </select>
              )}

              {targetType === 'village' && (
                <select
                  value={villageId}
                required
                  onChange={(e) => setVillageId(e.target.value)}
                  className="focus-ring h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
                >
                  <option value="">—</option>
                {villages.map((v) => (
                    <option key={v.id} value={v.id}>
                      {villageName(v.name, lang)}
                    </option>
                  ))}
                </select>
              )}

              {targetType === 'booking' && (
                <select
                  value={bookingId}
                required
                  onChange={(e) => setBookingId(e.target.value)}
                  className="focus-ring h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
                >
                  <option value="">—</option>
                {bookings.filter((b) => b.status === 'booked' || b.status === 'in_progress').map((b) => (
                    <option key={b.id} value={b.id}>
                      #{b.id} — {(lang === 'hi' && b.farmer_name_hi) || b.farmer_name} ({b.machine_code})
                    </option>
                  ))}
                </select>
              )}

              <div>
                <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                  {t('staff.messages.msgType')}
                </label>
                <div className="flex flex-wrap gap-1.5">
                  {Object.keys(TEMPLATES).filter((k) => targetType === 'booking' || !NEEDS_BOOKING.includes(k)).map((k) => (
                    <button
                      key={k}
                      type="button"
                      onClick={() => handleTypeChange(k)}
                      className={`cursor-pointer rounded-full px-3 py-1 text-xs font-medium transition ${
                        msgType === k
                          ? 'bg-emerald-600 text-white'
                          : 'bg-slate-100 text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300'
                      }`}
                    >
                      {t(`notifications.types.${k}`, { defaultValue: k })}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  {t('staff.messages.textHi')}
                </label>
                <textarea
                  maxLength={300}
                  rows={3}
                  value={textHi}
                  onChange={(e) => setTextHi(e.target.value)}
                  className="focus-ring w-full rounded-xl border border-slate-300 bg-white p-3 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                  required
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  {t('staff.messages.textEn')}
                </label>
                <textarea
                  maxLength={300}
                  rows={3}
                  value={textEn}
                  onChange={(e) => setTextEn(e.target.value)}
                  className="focus-ring w-full rounded-xl border border-slate-300 bg-white p-3 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                  required
                />
              </div>

              <ActionGuard module="notifications" action="create">
                <Button type="submit" size="lg" className="w-full" disabled={sendMutation.isPending}>
                  {sendMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                  {t('staff.messages.send')}
                </Button>
              </ActionGuard>
            </CardContent>
          </Card>
        </form>

        {/* Live message preview */}
        <div className="lg:col-span-5">
          <Card className="sticky top-20">
            <CardHeader className="pb-2">
              <div className="flex items-center justify-between">
                <CardTitle className="text-sm">{t('staff.messages.preview')}</CardTitle>
                <Badge variant="emerald">{t(`notifications.types.${msgType}`, { defaultValue: msgType })}</Badge>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-3.5 text-sm text-slate-900 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-slate-100">
                <p className="mb-1 text-[11px] font-semibold text-emerald-700 uppercase dark:text-emerald-400">
                  SMS + In-App (हिन्दी)
                </p>
                <p className="leading-relaxed">{textHi || '—'}</p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-700 dark:border-slate-800 dark:bg-slate-800/50 dark:text-slate-300">
                <p className="mb-1 text-[11px] font-semibold text-slate-500 uppercase">In-App (English)</p>
                <p className="leading-relaxed">{textEn || '—'}</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
