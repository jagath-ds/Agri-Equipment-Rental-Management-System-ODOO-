import { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { CalendarPlus, Plus } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { createFarmerQuick } from '@/api/staff';
import { useApiQuery } from '@/hooks/useApiQuery';
import { usePermissions } from '@/hooks/usePermissions';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { villageName } from '@/lib/names';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { DataTable } from '@/components/shared/DataTable';
import { FormDialog } from '@/components/shared/FormDialog';
import { SmsLanguageChoice } from '@/components/shared/SmsLanguageChoice';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';

const EMPTY_FORM = {
  name: '',
  phone: '',
  village_id: '',
  field_name: '',
  unit: 'bigha',
  size: '',
  preferred_lang: 'hi',
};

// Staff Farmers directory with phone search, 30-second quick-create, and one-click Book Now.
export function FarmersPage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { can, isAllScope } = usePermissions();
  const canBookForFarmer = can('bookings', 'create') && isAllScope('bookings');

  const [searchParams] = useSearchParams();
  const callbackId = searchParams.get('callback_id');
  const [open, setOpen] = useState(searchParams.get('new') === '1');
  const [form, setForm] = useState({ ...EMPTY_FORM, phone: searchParams.get('phone') || '' });
  const [created, setCreated] = useState(null);

  const { data: farmers = [], isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['farmers'],
    path: API_PATHS.farmers,
  });
  const { data: villages = [] } = useApiQuery({
    queryKey: ['villages'],
    path: API_PATHS.villages,
    staleTime: 5 * 60 * 1000,
  });

  const createMutation = useMutation({
    mutationFn: createFarmerQuick,
    onSuccess: (farmer) => {
      ['farmers', 'fields', 'admin-users', 'audit-logs'].forEach((key) =>
        queryClient.invalidateQueries({ queryKey: [key] })
      );
      pushToast({ variant: 'success', title: t('staff.farmers.createdToast') });
      setOpen(false);
      setForm(EMPTY_FORM);
      setCreated(farmer);
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const handleSubmit = () => {
    const hasName = Boolean(form.field_name.trim());
    const hasSize = Boolean(form.size) && Number(form.size) > 0;
    if (hasName !== hasSize) {
      pushToast({ variant: 'error', title: t('staff.farmers.firstField') });
      return;
    }
    createMutation.mutate({
      name: form.name.trim(),
      phone: form.phone,
      village_id: Number(form.village_id),
      preferred_lang: form.preferred_lang,
      ...(hasName ? { field_name: form.field_name.trim(), size: Number(form.size), unit: form.unit } : {}),
    });
  };

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  const columns = [
    { key: 'name', header: t('staff.farmers.name'), render: (r) => (lang === 'hi' ? r.name_hi || r.name : r.name) },
    { key: 'phone', header: t('staff.farmers.phone'), render: (r) => <span className="font-mono">+91 {r.phone}</span> },
    { key: 'village_name', header: t('staff.farmers.village'), render: (r) => (villageName(r.village_name, lang)) },
    {
      key: 'preferred_lang',
      header: t('smsLanguage.title'),
      render: (r) => (r.preferred_lang === 'en' ? 'English' : 'हिन्दी'),
    },
    {
      key: 'group_discount_pct',
      header: lang === 'hi' ? 'समूह छूट' : 'Group Disc.',
      render: (r) => (r.group_discount_pct > 0 ? <Badge variant="emerald">{r.group_discount_pct}%</Badge> : '—'),
    },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            {t('staff.farmers.title')}
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('staff.farmers.subtitle')}</p>
        </div>
        <ActionGuard module="farmers" action="create">
          <Button onClick={() => setOpen(true)}>
            <Plus className="h-4 w-4" />
            {t('staff.farmers.quickCreate')}
          </Button>
        </ActionGuard>
      </div>

      <DataTable
        columns={columns}
        rows={farmers}
        searchableKeys={['name', 'name_hi', 'phone', 'village_name']}
        renderActions={(row) => (
          <ActionGuard module="bookings" action="create" requireAllScope>
            <Button
              variant="outline"
              size="sm"
              onClick={() => navigate(`/bookings/new?farmer_id=${row.id}&phone=${row.phone}`)}
            >
              <CalendarPlus className="h-4 w-4 text-emerald-600" />
              {t('staff.farmers.bookFor')}
            </Button>
          </ActionGuard>
        )}
      />

      <FormDialog
        open={Boolean(created)}
        title={t('staff.farmers.pinTitle', { name: created?.name })}
        description={t('staff.farmers.pinHint')}
        submitLabel={canBookForFarmer ? t('staff.farmers.bookFor') : t('errors.dismiss')}
        onClose={() => setCreated(null)}
        onSubmit={() => {
          if (canBookForFarmer) {
            navigate(`/bookings/new?farmer_id=${created.id}${callbackId ? `&callback_id=${callbackId}` : ''}`);
          } else {
            setCreated(null);
          }
        }}
      >
        <p className="text-center font-mono text-3xl font-bold tracking-[0.3em]">{created?.pin}</p>
        <p className="text-center text-sm text-slate-500">+91 {created?.phone}</p>
      </FormDialog>

      <FormDialog
        open={open}
        title={t('staff.farmers.quickCreate')}
        description={t('staff.farmers.subtitle')}
        onClose={() => setOpen(false)}
        onSubmit={handleSubmit}
        submitting={createMutation.isPending}
      >
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              {t('staff.farmers.name')}
            </label>
            <Input
              value={form.name}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              required
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              {t('staff.farmers.phone')}
            </label>
            <Input
              type="tel"
              inputMode="numeric"
              minLength={10}
              maxLength={10}
              value={form.phone}
              onChange={(e) => setForm((f) => ({ ...f, phone: e.target.value.replace(/\D/g, '') }))}
              required
            />
          </div>
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
            {t('staff.farmers.village')}
          </label>
          <select
            value={form.village_id}
            onChange={(e) => setForm((f) => ({ ...f, village_id: e.target.value }))}
            required
            className="focus-ring h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
          >
            <option value="">—</option>
            {villages.map((v) => (
              <option key={v.id} value={v.id}>
                {villageName(v.name, lang)}
              </option>
            ))}
          </select>
        </div>

        <SmsLanguageChoice
          value={form.preferred_lang}
          onChange={(preferred_lang) => setForm((f) => ({ ...f, preferred_lang }))}
          hint={t('smsLanguage.hintStaff')}
        />

        <div className="grid grid-cols-1 gap-3 border-t border-slate-100 pt-3 sm:grid-cols-3 dark:border-slate-800">
          <div className="sm:col-span-3">
            <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              {t('staff.farmers.firstField')}
            </label>
            <Input
              value={form.field_name}
              onChange={(e) => setForm((f) => ({ ...f, field_name: e.target.value }))}
              placeholder="e.g. River Side Khet"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              {t('staff.farmers.areaUnit')}
            </label>
            <select
              value={form.unit}
              onChange={(e) => setForm((f) => ({ ...f, unit: e.target.value }))}
              className="focus-ring h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
            >
              <option value="bigha">{t('fields.bigha')}</option>
              <option value="acre">{t('fields.acre')}</option>
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              {t('staff.farmers.areaValue')}
            </label>
            <Input
              type="number"
              step="0.01"
              min="0"
              value={form.size}
              onChange={(e) => setForm((f) => ({ ...f, size: e.target.value }))}
            />
          </div>
        </div>
      </FormDialog>
    </div>
  );
}
