import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { KeyRound, Plus, UserCog } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { createUser, resetUserPassword, updateUser } from '@/api/admin';
import { useApiQuery } from '@/hooks/useApiQuery';
import { ME_QUERY_KEY, useMe } from '@/hooks/useMe';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { formatINR } from '@/lib/format';
import { villageName } from '@/lib/names';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { DataTable } from '@/components/shared/DataTable';
import { FormDialog } from '@/components/shared/FormDialog';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';

const ROLES = ['admin', 'owner', 'staff', 'operator', 'farmer'];

const EMPTY_FORM = {
  name: '', name_hi: '', preferred_lang: 'hi', phone: '', village_id: '', role: 'staff', password: '', hourly_wage: '', group_discount_pct: '',
};

// Admin Users management screen to add and edit accounts, switch roles, reset passwords, and activate/deactivate users.
export function UsersPage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();
  const { data: me } = useMe();
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(null);
  const [resetTarget, setResetTarget] = useState(null);
  const [newPassword, setNewPassword] = useState('');

  const { data: users = [], isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['admin-users'],
    path: API_PATHS.users,
  });
  const { data: villages = [] } = useApiQuery({ queryKey: ['villages'], path: API_PATHS.villages });

  const invalidate = (editedId) => {
    [
      'admin-users', 'farmers', 'operators', 'bookings', 'booking',
      'availability', 'operator-jobs', 'operator-job', 'notifications',
      'owner-report', 'village-dues', 'audit-logs', 'system-status',
    ].forEach((key) => queryClient.invalidateQueries({ queryKey: [key] }));
    if (editedId && editedId === me?.user?.id) {
      queryClient.invalidateQueries({ queryKey: ME_QUERY_KEY });
    }
  };

  const saveMutation = useMutation({
    mutationFn: ({ id, payload }) => (id ? updateUser(id, payload) : createUser(payload)),
    onSuccess: (_, vars) => {
      invalidate(vars.id);
      pushToast({ variant: 'success', title: t('admin.userSaved') });
      setForm(null);
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const resetMutation = useMutation({
    mutationFn: ({ id, password }) => resetUserPassword(id, password),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['audit-logs'] });
      pushToast({ variant: 'success', title: t('admin.saved') });
      setResetTarget(null);
      setNewPassword('');
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const openEdit = (user) => {
    setEditing(user);
    setForm({
      ...EMPTY_FORM,
      name: user.name,
      name_hi: user.name_hi || '',
      preferred_lang: user.preferred_lang || 'hi',
      phone: user.phone,
      role: user.role,
      village_id: user.village_id ?? '',
      hourly_wage: user.hourly_wage ?? '',
      group_discount_pct: user.group_discount_pct || '',
    });
  };

  const handleSubmit = () => {
    const payload = {
      name: form.name.trim(),
      name_hi: form.name_hi.trim() || null,
      preferred_lang: form.preferred_lang,
      phone: form.phone,
      role: form.role,
      village_id: form.village_id === '' ? null : Number(form.village_id),
      hourly_wage: form.role === 'operator' && form.hourly_wage !== '' ? Number(form.hourly_wage) : null,
      group_discount_pct: form.role === 'farmer' ? Number(form.group_discount_pct || 0) : 0,
      ...(editing ? {} : { password: form.password }),
    };
    saveMutation.mutate({ id: editing?.id, payload });
  };

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  const columns = [
    { key: 'name', header: t('admin.fields.name'), render: (r) => (lang === 'hi' ? r.name_hi || r.name : r.name) },
    { key: 'phone', header: t('admin.fields.phone'), render: (r) => <span className="font-mono">+91 {r.phone}</span> },
    { key: 'village', header: t('admin.fields.village'), render: (r) => villageName(r.village, lang) },
    { key: 'role', header: t('admin.fields.role'), render: (r) => <Badge variant="outline" className="capitalize">{r.role}</Badge> },
    {
      key: 'details',
      header: lang === 'hi' ? 'विवरण' : 'Details',
      render: (r) => {
        if (r.role === 'operator') {
          return (
            <span className="text-xs text-slate-600 dark:text-slate-400">
              {r.hourly_wage != null ? `${formatINR(r.hourly_wage)}/h` : '—'}
              {r.on_leave ? ` • ${t('staff.machines.onLeave')}` : ''}
            </span>
          );
        }
        if (r.role === 'farmer' && r.group_discount_pct > 0) {
          return <Badge variant="emerald">{r.group_discount_pct}%</Badge>;
        }
        return '—';
      },
    },
    {
      key: 'is_active',
      header: t('admin.fields.status'),
      render: (r) => (
        <Badge variant={r.is_active ? 'emerald' : 'red'}>
          {r.is_active ? (lang === 'hi' ? 'सक्रिय' : 'Active') : (lang === 'hi' ? 'निष्क्रिय' : 'Inactive')}
        </Badge>
      ),
    },
  ];
  const change = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));
  const selectClass =
    'focus-ring h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900';

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            <UserCog className="h-6 w-6 text-emerald-600" />
            {t('admin.usersTitle')}
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('admin.usersSubtitle')}</p>
        </div>
        <ActionGuard module="users" action="create" requireAllScope>
          <Button
            onClick={() => {
              setEditing(null);
              setForm(EMPTY_FORM);
            }}
          >
            <Plus className="h-4 w-4" />
            {t('admin.addUser')}
          </Button>
        </ActionGuard>
      </div>

      <DataTable
        columns={columns}
        rows={users}
        searchableKeys={['name', 'name_hi', 'phone', 'village', 'role']}
        filterField="role"
        filterOptions={ROLES.map((r) => ({ value: r, label: r }))}
        renderActions={(row) => {
          const isSelf = row.id === me?.user?.id;
          return (
            <ActionGuard module="users" action="update" requireAllScope>
              <Button variant="outline" size="sm" onClick={() => openEdit(row)}>
                {t('admin.edit')}
              </Button>
              <Button
                variant="ghost"
                size="icon"
                aria-label={t('admin.fields.password')}
                onClick={() => {
                  setResetTarget(row);
                  setNewPassword('');
                }}
              >
                <KeyRound className="h-4 w-4" />
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={saveMutation.isPending || (isSelf && row.is_active)}
                onClick={() => {
                  if (row.is_active && !window.confirm(`${t('admin.deactivate')}: ${row.name}?`)) return;
                  saveMutation.mutate({ id: row.id, payload: { is_active: !row.is_active } });
                }}
              >
                {row.is_active ? t('admin.deactivate') : t('admin.activate')}
              </Button>
            </ActionGuard>
          );
        }}
      />

      <FormDialog
        open={Boolean(form)}
        title={editing ? t('admin.editUser') : t('admin.addUser')}
        onClose={() => setForm(null)}
        submitting={saveMutation.isPending}
        onSubmit={handleSubmit}
      >
        {form && (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="user-name" className="mb-1 block text-xs font-medium">{t('admin.fields.name')}</label>
              <Input id="user-name" value={form.name} onChange={change('name')} required />
            </div>
            <div>
              <label htmlFor="user-name-hi" className="mb-1 block text-xs font-medium">{t('admin.fields.name')} (हिन्दी)</label>
              <Input id="user-name-hi" value={form.name_hi} onChange={change('name_hi')} />
            </div>
            <div>
              <label htmlFor="user-phone" className="mb-1 block text-xs font-medium">{t('admin.fields.phone')}</label>
              <Input
                id="user-phone"
                type="tel"
                inputMode="numeric"
                minLength={10}
                maxLength={10}
                value={form.phone}
                onChange={(e) => setForm((f) => ({ ...f, phone: e.target.value.replace(/\D/g, '') }))}
                required
              />
            </div>
            <div>
              <label htmlFor="user-role" className="mb-1 block text-xs font-medium">{t('admin.fields.role')}</label>
              <select
                id="user-role"
                value={form.role}
                disabled={editing?.id === me?.user?.id}
                onChange={change('role')}
                className={selectClass}
              >
                {ROLES.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="user-village" className="mb-1 block text-xs font-medium">{t('admin.fields.village')}</label>
              <select id="user-village" value={form.village_id} onChange={change('village_id')} className={selectClass}>
                <option value="">—</option>
                {villages.map((v) => (
                  <option key={v.id} value={v.id}>
                    {villageName(v.name, lang)}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="user-lang" className="mb-1 block text-xs font-medium">Language</label>
              <select id="user-lang" value={form.preferred_lang} onChange={change('preferred_lang')} className={selectClass}>
                <option value="hi">हिन्दी</option>
                <option value="en">English</option>
              </select>
            </div>
            {form.role === 'operator' && (
              <div>
                <label htmlFor="user-wage" className="mb-1 block text-xs font-medium">{t('admin.fields.hourly_wage')}</label>
                <Input id="user-wage" type="number" min="0" step="0.01" value={form.hourly_wage} onChange={change('hourly_wage')} required />
              </div>
            )}
            {form.role === 'farmer' && (
              <div>
                <label htmlFor="user-discount" className="mb-1 block text-xs font-medium">{t('admin.fields.group_discount_pct')}</label>
                <Input id="user-discount" type="number" min="0" max="100" step="0.01" value={form.group_discount_pct} onChange={change('group_discount_pct')} />
              </div>
            )}
            {!editing && (
              <div>
                <label htmlFor="user-password" className="mb-1 block text-xs font-medium">{t('admin.fields.password')}</label>
                <Input id="user-password" type="password" autoComplete="new-password" minLength={4} value={form.password} onChange={change('password')} required />
              </div>
            )}
          </div>
        )}
      </FormDialog>

      <FormDialog
        open={Boolean(resetTarget)}
        title={`${t('admin.fields.password')} — ${resetTarget?.name || ''}`}
        onClose={() => {
          setResetTarget(null);
          setNewPassword('');
        }}
        submitting={resetMutation.isPending}
        onSubmit={() => resetMutation.mutate({ id: resetTarget.id, password: newPassword })}
      >
        <div>
          <label htmlFor="reset-password" className="mb-1 block text-xs font-medium">{t('admin.fields.password')}</label>
          <Input
            id="reset-password"
            type="password"
            autoComplete="new-password"
            minLength={4}
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            required
          />
        </div>
      </FormDialog>
    </div>
  );
}
