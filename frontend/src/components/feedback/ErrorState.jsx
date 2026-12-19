import { AlertTriangle, CalendarClock, FileQuestion, RefreshCw, WifiOff } from 'lucide-react';
import { useI18n } from '@/i18n';
import { Button } from '@/components/ui/Button';
import { formatIST } from '@/lib/format';

// 404 "Record not found" state for missing rows or records outside "own" scope.
export function NotFoundState({ message, onBack, onHome }) {
  const { t } = useI18n();
  return (
    <div className="mx-auto flex max-w-md flex-col items-center justify-center rounded-2xl border border-slate-200 bg-white px-6 py-12 text-center shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-red-50 text-red-600 dark:bg-red-950/60 dark:text-red-400">
        <FileQuestion className="h-7 w-7" />
      </div>
      <p className="text-xs font-semibold tracking-wider text-red-600 uppercase dark:text-red-400">404</p>
      <h2 className="mt-1 text-xl font-bold text-slate-900 dark:text-slate-100">{t('errors.404Title')}</h2>
      <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">{message || t('errors.404Desc')}</p>
      <div className="mt-6 flex flex-wrap items-center justify-center gap-2">
        {onBack && (
          <Button variant="outline" onClick={onBack}>
            {t('errors.goBack')}
          </Button>
        )}
        {onHome && <Button onClick={onHome}>{t('errors.goHome')}</Button>}
      </div>
    </div>
  );
}

// Network error card with a retry button.
export function NetworkErrorState({ message, onRetry }) {
  const { t } = useI18n();
  return (
    <div className="mx-auto flex max-w-md flex-col items-center justify-center rounded-2xl border border-amber-200 bg-amber-50/70 px-6 py-10 text-center dark:border-amber-900 dark:bg-amber-950/40">
      <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-amber-100 text-amber-700 dark:bg-amber-900/60 dark:text-amber-300">
        <WifiOff className="h-6 w-6" />
      </div>
      <h3 className="text-lg font-semibold text-amber-950 dark:text-amber-100">{t('errors.networkTitle')}</h3>
      <p className="mt-1.5 text-sm text-amber-900/80 dark:text-amber-200/80">{message || t('errors.networkDesc')}</p>
      {onRetry && (
        <Button variant="warning" className="mt-5" onClick={onRetry}>
          <RefreshCw className="h-4 w-4" />
          {t('errors.retry')}
        </Button>
      )}
    </div>
  );
}

// 409 slot-conflict banner displaying the backend message and one-click next free slot button.
export function ConflictBanner({ error, onSelectSlot, onDismiss }) {
  const { t, lang } = useI18n();
  if (!error) return null;
  const slot = error.suggestedSlot;

  return (
    <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-red-950 dark:border-red-900 dark:bg-red-950/50 dark:text-red-100">
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-red-600 dark:text-red-400" />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold">{t('errors.409Title')}</p>
          <p className="mt-0.5 text-sm opacity-90">{error.message}</p>
          {slot && (
            <div className="mt-3 flex flex-wrap items-center gap-3 rounded-lg border border-red-200/80 bg-white/80 p-3 dark:border-red-800/70 dark:bg-slate-900/70">
              <CalendarClock className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
              <div className="min-w-0 flex-1 text-xs">
                <p className="font-medium text-slate-600 dark:text-slate-400">{t('errors.slotSuggested')}</p>
                <p className="font-semibold text-slate-900 dark:text-slate-100">
                  {formatIST(slot.start_at || slot.start, lang)}
                  {slot.machine_code ? ` — ${slot.machine_code}` : ''}
                </p>
              </div>
              {onSelectSlot && (
                <Button size="sm" onClick={() => onSelectSlot(slot)}>
                  {t('errors.409UseSlot')}
                </Button>
              )}
            </div>
          )}
        </div>
        {onDismiss && (
          <Button variant="ghost" size="sm" onClick={onDismiss}>
            {t('errors.dismiss')}
          </Button>
        )}
      </div>
    </div>
  );
}
