import { NavLink } from 'react-router-dom';
import { Sprout, X } from 'lucide-react';
import { useI18n } from '@/i18n';
import { usePermissions } from '@/hooks/usePermissions';
import { cn } from '@/lib/utils';
import { NAV_ITEMS, SECTION_ORDER } from './moduleNav';

// Dynamic sidebar built ONLY from modules where /api/me grants can_read === true.
export function Sidebar({ open, onClose }) {
  const { t } = useI18n();
  const { can, isAllScope } = usePermissions();

  const visibleItems = NAV_ITEMS.filter((item) => {
    if (!can(item.module, 'read')) return false;
    if (item.requireAction && !can(item.module, item.requireAction)) return false;
    if (item.requireAllScope && !isAllScope(item.module)) return false;
    return true;
  });

  const grouped = visibleItems.reduce((acc, item) => {
    if (!acc[item.section]) acc[item.section] = [];
    acc[item.section].push(item);
    return acc;
  }, {});

  const sections = SECTION_ORDER.filter((sec) => grouped[sec]?.length);

  const navContent = (
    <div className="flex h-full flex-col bg-white dark:bg-slate-900">
      <div className="flex h-16 shrink-0 items-center justify-between border-b border-slate-200 px-4 dark:border-slate-800">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-emerald-600 text-white shadow-sm">
            <Sprout className="h-5 w-5" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-bold text-slate-900 dark:text-slate-100">{t('app.name')}</p>
            <p className="truncate text-[11px] text-slate-500 dark:text-slate-400">{t('app.tagline')}</p>
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="cursor-pointer rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 lg:hidden dark:hover:bg-slate-800"
          aria-label={t('app.closeMenu')}
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
        {sections.length === 0 ? (
          <p className="px-2 text-xs text-slate-500 dark:text-slate-400">{t('nav.noModules')}</p>
        ) : (
          sections.map((sectionKey) => (
            <div key={sectionKey}>
              <p className="mb-1.5 px-2.5 text-[11px] font-semibold tracking-wider text-slate-400 uppercase dark:text-slate-500">
                {t(`nav.sections.${sectionKey}`)}
              </p>
              <ul className="space-y-0.5">
                {grouped[sectionKey].map((item) => {
                  const Icon = item.icon;
                  return (
                    <li key={item.key}>
                      <NavLink
                        to={item.path}
                        onClick={onClose}
                        className={({ isActive }) =>
                          cn(
                            'flex min-h-10 items-center gap-2.5 rounded-xl px-2.5 py-2 text-sm font-medium transition-colors',
                            isActive
                              ? 'bg-emerald-50 text-emerald-800 dark:bg-emerald-950/70 dark:text-emerald-300'
                              : 'text-slate-700 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800/80'
                          )
                        }
                      >
                        <Icon className="h-4 w-4 shrink-0" />
                        <span className="truncate">{t(item.labelKey)}</span>
                      </NavLink>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))
        )}
      </nav>

      <div className="border-t border-slate-200 px-4 py-3 text-[11px] text-slate-500 dark:border-slate-800 dark:text-slate-400">
        {t('app.istNote')}
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden w-64 shrink-0 border-r border-slate-200 lg:block print:hidden dark:border-slate-800">
        <div className="sticky top-0 h-screen">{navContent}</div>
      </aside>
      {open && (
        <div className="fixed inset-0 z-40 flex lg:hidden print:hidden" role="dialog" aria-modal="true">
          <div className="fixed inset-0 bg-slate-950/50 backdrop-blur-[1px]" onClick={onClose} />
          <div className="relative z-10 h-full w-72 max-w-[85vw] shadow-xl">{navContent}</div>
        </div>
      )}
    </>
  );
}
