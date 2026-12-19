import { CheckCircle2, Clock, XCircle } from 'lucide-react';
import { CLOSES_AT, OPENS_AT } from '@/hooks/useTimeCheck';
import { useI18n } from '@/i18n';
import { formatIST, formatISTTime } from '@/lib/format';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';

const SUGGESTED_HOURS = 2;

function clock(iso) {
  return iso.slice(11, 16);
}

function suggestEnd(freeWindow) {
  const [hours, minutes] = clock(freeWindow.start_at).split(':');
  const end = `${String(Number(hours) + SUGGESTED_HOURS).padStart(2, '0')}:${minutes}`;
  return end < clock(freeWindow.end_at) ? end : clock(freeWindow.end_at);
}

export function TimeChooser({ value, onChange, time }) {
  const { t, lang } = useI18n();
  const { day, check, problem, isFree } = time;
  const free = day.data?.free || [];
  const next = check.data?.next_free_slot;

  return (
    <div className="space-y-4">
      <div>
        <p className="mb-1.5 text-sm font-medium text-slate-700 dark:text-slate-300">{t('book.freeTimes')}</p>
        {day.isLoading && <p className="text-sm text-slate-500">{t('book.loadingSlots')}</p>}
        {day.error && <p className="text-sm text-red-700 dark:text-red-400">{day.error.message}</p>}
        {day.data && free.length === 0 && <p className="text-sm text-slate-500">{t('book.noSlots')}</p>}
        <div className="flex flex-wrap gap-2">
          {free.map((freeWindow) => (
            <button
              key={freeWindow.start_at}
              type="button"
              onClick={() =>
                onChange({ ...value, start: clock(freeWindow.start_at), end: suggestEnd(freeWindow) })
              }
              className="cursor-pointer rounded-full border border-emerald-300 bg-emerald-50 px-3.5 py-2 text-sm font-semibold text-emerald-800 hover:bg-emerald-100 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300"
            >
              {formatISTTime(freeWindow.start_at, lang)} – {formatISTTime(freeWindow.end_at, lang)}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3">
        {['start', 'end'].map((name) => (
          <div key={name}>
            <label htmlFor={`time-${name}`} className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
              {t(`book.${name}Time`)}
            </label>
            <Input
              id={`time-${name}`}
              className="h-12 rounded-xl text-base font-semibold"
              type="time"
              min={OPENS_AT}
              max={CLOSES_AT}
              value={value[name]}
              onChange={(e) => onChange({ ...value, [name]: e.target.value })}
            />
          </div>
        ))}
      </div>
      <p className="text-xs text-slate-500 dark:text-slate-400">{t('book.hoursHint')}</p>

      {problem && (
        <p role="alert" className="flex items-center gap-2 text-sm font-medium text-red-700 dark:text-red-400">
          <XCircle className="h-4 w-4 shrink-0" />
          {problem}
        </p>
      )}
      {!problem && check.isLoading && (
        <p className="flex items-center gap-2 text-sm text-slate-500">
          <Clock className="h-4 w-4 shrink-0" />
          {t('book.loadingSlots')}
        </p>
      )}
      {!problem && isFree && (
        <p className="flex items-center gap-2 rounded-xl border border-emerald-300 bg-emerald-50 p-3 text-sm font-semibold text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300">
          <CheckCircle2 className="h-5 w-5 shrink-0" />
          {t('book.timeIsFree', {
            machine: [check.data.machine_code, check.data.tractor_code].filter(Boolean).join(' + '),
            operator: (lang === 'hi' && check.data.operator_name_hi) || check.data.operator_name,
          })}
        </p>
      )}
      {!problem && check.data?.available === false && (
        <div className="space-y-2 rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-200">
          <p className="font-semibold">{t('book.timeIsTaken')}</p>
          {next && (
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span>
                {t('book.nextFree')}: {formatIST(next.start_at, lang)} – {formatISTTime(next.end_at, lang)}
              </span>
              <Button
                size="sm"
                onClick={() =>
                  onChange({ date: next.start_at.slice(0, 10), start: clock(next.start_at), end: clock(next.end_at) })
                }
              >
                {t('book.useThisTime')}
              </Button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
