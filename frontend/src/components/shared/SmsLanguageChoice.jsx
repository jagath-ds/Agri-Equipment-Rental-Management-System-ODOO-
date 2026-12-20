import { MessageSquareText } from 'lucide-react';
import { useI18n } from '@/i18n';

const LANGUAGES = [
  { value: 'hi', label: 'हिन्दी' },
  { value: 'en', label: 'English' },
];

export function SmsLanguageChoice({ value, onChange, hint }) {
  const { t } = useI18n();
  return (
    <fieldset>
      <legend className="mb-1.5 flex items-center gap-1.5 text-sm font-medium text-slate-700 dark:text-slate-300">
        <MessageSquareText className="h-4 w-4 text-emerald-600" />
        {t('smsLanguage.title')}
      </legend>
      <div className="grid grid-cols-2 gap-2">
        {LANGUAGES.map((language) => {
          const active = value === language.value;
          return (
            <button
              key={language.value}
              type="button"
              aria-pressed={active}
              onClick={() => onChange(language.value)}
              className={`focus-ring h-12 cursor-pointer rounded-xl border text-base font-semibold transition ${
                active
                  ? 'border-emerald-600 bg-emerald-50 text-emerald-800 ring-2 ring-emerald-500/20 dark:bg-emerald-950/60 dark:text-emerald-300'
                  : 'border-slate-300 bg-white text-slate-700 hover:border-slate-400 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300'
              }`}
            >
              {language.label}
            </button>
          );
        })}
      </div>
      {hint && <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">{hint}</p>}
    </fieldset>
  );
}
