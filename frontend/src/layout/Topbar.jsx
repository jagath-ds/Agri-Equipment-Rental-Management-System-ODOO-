import { useNavigate } from 'react-router-dom';
import { Languages, LogOut, Menu, Moon, Sun } from 'lucide-react';
import { USE_MOCK } from '@/api/client';
import { useI18n } from '@/i18n';
import { useSignOut } from '@/hooks/useMe';
import { useTheme } from '@/hooks/useTheme';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';

// Shared top bar displaying API mode badge, user role pill, EN/HI toggle, theme toggle, and sign-out.
export function Topbar({ me, onOpenMenu }) {
  const { lang, toggleLang, t } = useI18n();
  const { theme, toggleTheme } = useTheme();
  const signOut = useSignOut();
  const navigate = useNavigate();

  const displayName = lang === 'hi' ? me?.user?.name_hi || me?.user?.name : me?.user?.name;
  const initials = (me?.user?.name || 'U')
    .split(' ')
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const handleLogout = async () => {
    await signOut();
    navigate('/login', { replace: true });
  };

  return (
    <header className="sticky top-0 z-30 flex h-16 shrink-0 items-center justify-between gap-2 border-b border-slate-200 bg-white/95 px-3 backdrop-blur-sm sm:px-5 dark:border-slate-800 dark:bg-slate-900/95">
      <div className="flex items-center gap-2">
        <Button variant="ghost" size="icon" className="lg:hidden" onClick={onOpenMenu} aria-label={t('app.openMenu')}>
          <Menu className="h-5 w-5" />
        </Button>
        <Badge variant={USE_MOCK ? 'amber' : 'emerald'}>
          {USE_MOCK ? t('app.mockBadge') : t('app.liveBadge')}
        </Badge>
        {me?.role?.name && (
          <Badge variant="outline" className="hidden capitalize sm:inline-flex">
            {me.role.name}
          </Badge>
        )}
      </div>

      <div className="flex items-center gap-1.5 sm:gap-2">
        <Button variant="outline" size="sm" onClick={toggleLang}>
          <Languages className="h-4 w-4" />
          <span>{t('app.switchLang')}</span>
        </Button>

        <Button
          variant="ghost"
          size="icon"
          onClick={toggleTheme}
          aria-label={theme === 'dark' ? t('app.lightMode') : t('app.darkMode')}
        >
          {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </Button>

        {me?.user && (
          <div className="hidden items-center gap-2 border-l border-slate-200 pl-2 sm:flex dark:border-slate-700">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-emerald-600 text-xs font-semibold text-white">
              {initials}
            </div>
            <div className="hidden max-w-36 leading-tight md:block">
              <p className="truncate text-xs font-semibold text-slate-900 dark:text-slate-100">{displayName}</p>
              <p className="truncate text-[11px] text-slate-500 dark:text-slate-400">{me.user.village || me.user.phone}</p>
            </div>
          </div>
        )}

        <Button variant="ghost" size="icon" onClick={handleLogout} title={t('app.logout')} aria-label={t('app.logout')}>
          <LogOut className="h-4 w-4" />
        </Button>
      </div>
    </header>
  );
}
