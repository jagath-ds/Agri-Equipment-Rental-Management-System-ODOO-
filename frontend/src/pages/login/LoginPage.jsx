import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Languages, Loader2, Moon, ShieldCheck, Sprout, Sun, Tractor, UserCheck } from 'lucide-react';
import { fetchMe, loginWithPhonePassword } from '@/api/auth';
import { setToken } from '@/api/client';
import { DEMO_USERS } from '@/api/demoUsers';
import { villageName } from '@/lib/names';
import { ME_QUERY_KEY } from '@/hooks/useMe';
import { computeLandingPath } from '@/hooks/usePermissions';
import { useTheme } from '@/hooks/useTheme';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

// Never allow the one-click dev login picker inside production builds.
const SHOW_DEV_PICKER =
  import.meta.env.DEV && String(import.meta.env.VITE_SHOW_DEV_PICKER || 'false') === 'true';

const STANDARD_RATES = [
  { label_en: 'Tractor + Rotavator', label_hi: 'ट्रैक्टर + रोटावेटर', rate: '₹1,000 / hr' },
  { label_en: 'Seed Drill (w/ tractor)', label_hi: 'सीड ड्रिल (ट्रैक्टर सहित)', rate: '₹900 / acre' },
  { label_en: 'Combine Harvester', label_hi: 'कम्बाइन हार्वेस्टर', rate: '₹2,000 / acre' },
  { label_en: 'Straw Reaper (w/ tractor)', label_hi: 'स्ट्रॉ रीपर (ट्रैक्टर सहित)', rate: '₹800 / acre' },
  { label_en: 'Small Tools', label_hi: 'छोटे औजार', rate: '₹300 / day + ₹1,000' },
];

// Single phone + password login page for all 5 roles with a dev-only seeded user picker.
export function LoginPage() {
  const { lang, setLang, toggleLang, t } = useI18n();
  const { theme, toggleTheme } = useTheme();
  const { pushToast } = useToast();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [formError, setFormError] = useState('');

  const loginMutation = useMutation({
    mutationFn: loginWithPhonePassword,
    onSuccess: async (res) => {
      setFormError('');
      queryClient.clear();
      setToken(res.access_token);
      try {
        const me = await queryClient.fetchQuery({ queryKey: ME_QUERY_KEY, queryFn: fetchMe });
        if (me?.user?.preferred_lang) {
          setLang(me.user.preferred_lang);
        }
        navigate(computeLandingPath(me?.permissions), { replace: true });
      } catch (err) {
        setToken(null);
        const message = err?.message || t('errors.networkDesc');
        setFormError(message);
        pushToast({ variant: 'error', title: message });
      }
    },
    onError: (err) => {
      setFormError(err.message);
      pushToast({ variant: 'error', title: err.message });
    },
  });

  const handleSubmit = (e) => {
    e.preventDefault();
    setFormError('');
    loginMutation.mutate({ phone, password });
  };

  const handleDevPick = (user) => {
    setFormError('');
    setPhone(user.phone);
    setPassword('password');
    loginMutation.mutate({ phone: user.phone, password: 'password' });
  };

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
        <div className="flex items-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-600 text-white shadow-sm">
            <Sprout className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-bold text-slate-900 dark:text-slate-100">{t('app.name')}</p>
            <p className="text-xs text-slate-500 dark:text-slate-400">{t('app.tagline')}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={toggleLang}>
            <Languages className="h-4 w-4" />
            {t('app.switchLang')}
          </Button>
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleTheme}
            aria-label={theme === 'dark' ? t('app.lightMode') : t('app.darkMode')}
          >
            {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </Button>
        </div>
      </div>

      <div className="mx-auto grid max-w-6xl grid-cols-1 gap-6 px-4 pb-10 sm:px-6 lg:grid-cols-12">
        <div className="flex flex-col justify-between gap-6 rounded-3xl bg-emerald-700 p-6 text-white shadow-lg sm:p-8 lg:col-span-5 dark:bg-emerald-900">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs font-medium">
              <Tractor className="h-3.5 w-3.5" />
              <span>Depalpur • Sanwer • Mhow • Betma • Hatod</span>
            </div>
            <h1 className="mt-5 text-2xl font-bold tracking-tight sm:text-3xl">{t('login.title')}</h1>
            <p className="mt-2 text-sm leading-relaxed text-emerald-100">{t('login.subtitle')}</p>

            <div className="mt-7 rounded-2xl bg-white/10 p-4 backdrop-blur-sm">
              <p className="mb-3 text-xs font-semibold tracking-wider text-emerald-100 uppercase">
                {t('login.ratesTitle')}
              </p>
              <ul className="space-y-2 text-sm">
                {STANDARD_RATES.map((item) => (
                  <li key={item.label_en} className="flex items-center justify-between gap-2">
                    <span className="text-emerald-50">{lang === 'hi' ? item.label_hi : item.label_en}</span>
                    <span className="font-semibold whitespace-nowrap">{item.rate}</span>
                  </li>
                ))}
              </ul>
              <p className="mt-3 border-t border-white/15 pt-2.5 text-[11px] text-emerald-100">
                {t('login.ratesNote')}
              </p>
            </div>
          </div>
          <p className="text-xs text-emerald-100/90">{t('app.istNote')}</p>
        </div>

        <div className="flex flex-col gap-5 lg:col-span-7">
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">{t('login.signIn')}</CardTitle>
            </CardHeader>
            <CardContent className="pb-6">
              {formError && (
                <div className="mb-4 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-800 dark:border-red-900 dark:bg-red-950/50 dark:text-red-300">
                  {formError}
                </div>
              )}
              <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                    {t('login.phone')}
                  </label>
                  <div className="flex items-center gap-2">
                    <span className="flex h-12 items-center rounded-xl border border-slate-300 bg-slate-100 px-3 text-sm font-medium text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300">
                      +91
                    </span>
                    <Input
                      className="h-12 rounded-xl text-base"
                      type="tel"
                      inputMode="numeric"
                      maxLength={10}
                      value={phone}
                      onChange={(e) => setPhone(e.target.value.replace(/\D/g, ''))}
                      placeholder={t('login.phonePlaceholder')}
                      required
                    />
                  </div>
                </div>

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                    {t('login.password')}
                  </label>
                  <Input
                    className="h-12 rounded-xl text-base"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder={t('login.passwordPlaceholder')}
                    autoComplete="current-password"
                    required
                  />
                </div>

                <Button type="submit" size="lg" className="w-full" disabled={loginMutation.isPending}>
                  {loginMutation.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
                  {loginMutation.isPending ? t('login.signingIn') : t('login.signIn')}
                </Button>
              </form>
            </CardContent>
          </Card>

          {SHOW_DEV_PICKER && (
            <Card>
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between gap-2">
                  <CardTitle className="flex items-center gap-2 text-sm">
                    <ShieldCheck className="h-4 w-4 text-emerald-600" />
                    {t('login.devPickerTitle')}
                  </CardTitle>
                  <Badge variant="amber">DEV</Badge>
                </div>
                <p className="text-xs text-slate-500 dark:text-slate-400">{t('login.devPickerHint')}</p>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  {DEMO_USERS.map((user) => (
                    <button
                      key={user.id}
                      type="button"
                      disabled={loginMutation.isPending}
                      onClick={() => handleDevPick(user)}
                      className="focus-ring flex cursor-pointer items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-left transition hover:border-emerald-400 hover:bg-emerald-50/70 disabled:opacity-50 dark:border-slate-700 dark:bg-slate-800/70 dark:hover:border-emerald-600 dark:hover:bg-emerald-950/40"
                    >
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold text-slate-900 dark:text-slate-100">
                          {lang === 'hi' ? user.name_hi : user.name}
                        </p>
                        <p className="truncate text-xs text-slate-500 dark:text-slate-400">
                          {villageName(user.village, lang)} • +91 {user.phone}
                        </p>
                      </div>
                      <Badge variant={user.role === 'farmer' ? 'emerald' : 'outline'} className="shrink-0 capitalize">
                        <UserCheck className="h-3 w-3" />
                        {user.role}
                      </Badge>
                    </button>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
