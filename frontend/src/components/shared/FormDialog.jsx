import { useEffect } from 'react';
import { Loader2, X } from 'lucide-react';
import { useI18n } from '@/i18n';
import { Button } from '@/components/ui/Button';

// Reusable create/edit modal dialog with Escape close and pending mutation lock.
export function FormDialog({
  open,
  title,
  description,
  onClose,
  onSubmit,
  submitLabel,
  submitting = false,
  submitDisabled = false,
  children,
  maxWidthClass = 'max-w-lg',
}) {
  const { t } = useI18n();

  useEffect(() => {
    if (!open) return undefined;
    const onKeyDown = (e) => {
      if (e.key === 'Escape' && !submitting) onClose?.();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [open, submitting, onClose]);

  if (!open) return null;

  const handleSubmit = (e) => {
    e.preventDefault();
    onSubmit?.(e);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4" role="dialog" aria-modal="true">
      <div
        className="fixed inset-0 bg-slate-950/55 backdrop-blur-[1px]"
        onClick={() => {
          if (!submitting) onClose?.();
        }}
      />
      <div
        className={`relative z-10 w-full ${maxWidthClass} overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-slate-800 dark:bg-slate-900`}
      >
        <div className="flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-4 dark:border-slate-800">
          <div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">{title}</h2>
            {description && <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{description}</p>}
          </div>
          <button
            type="button"
            disabled={submitting}
            onClick={onClose}
            className="cursor-pointer rounded-lg p-1 text-slate-500 hover:bg-slate-100 disabled:opacity-40 dark:hover:bg-slate-800"
            aria-label={t('dialog.cancel')}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="max-h-[70vh] space-y-4 overflow-y-auto px-5 py-4">{children}</div>
          <div className="flex items-center justify-end gap-2 border-t border-slate-200 bg-slate-50 px-5 py-3 dark:border-slate-800 dark:bg-slate-900/60">
            <Button variant="outline" onClick={onClose} disabled={submitting}>
              {t('dialog.cancel')}
            </Button>
            <Button type="submit" disabled={submitting || submitDisabled}>
              {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
              {submitting ? t('dialog.saving') : submitLabel || t('dialog.save')}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
