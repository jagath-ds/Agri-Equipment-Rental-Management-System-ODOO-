import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Plus, UserCog } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { createUser, updateUser } from '@/api/admin';
import { useApiQuery } from '@/hooks/useApiQuery';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { DataTable } from '@/components/shared/DataTable';
import { FormDialog } from '@/components/shared/FormDialog';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';

const ROLES = ['admin', 'owner', 'staff', 'operator', 'farmer'];

// Admin Users management screen to add accounts, switch roles, and activate/deactivate users.
export function UsersPage() {
  const { t } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();

  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ name: '', phone: '', village: 'Depalpur', role: 'staff', password: 'password' });

  const { data: users = [], isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['admin-users'],
    path: API_PATHS.users,
  });

  const createMutation = useMutation({
    mutationFn: createUser,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-users'] });
      pushToast({ variant: 'success', title: 'User created.' });
      setOpen(false);
      setForm({ name: '', phone: '', village: 'Depalpur', role: 'staff', password: 'password' });
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, payload }) => updateUser(id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-users'] });
      pushToast({ variant: 'success', title: 'User updated.' });
    },
  });

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  const columns = [
    { key: 'name', header: 'Name' },
    { key: 'phone', header: 'Phone', render: (r) => <span className="font-mono">+91 {r.phone}</span> },
    { key: 'village', header: 'Village' },
    { key: 'role', header: 'Role', render: (r) => <Badge variant="outline" className="capitalize">{r.role}</Badge> },
    {
      key: 'is_active',
      header: 'Status',
      render: (r) => (
        <Badge variant={r.is_active ? 'emerald' : 'red'}>{r.is_active ? 'Active' : 'Inactive'}</Badge>
      ),
    },
  ];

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
        <ActionGuard module="users" action="create">
          <Button onClick={() => setOpen(true)}>
            <Plus className="h-4 w-4" />
            {t('admin.addUser')}
          </Button>
        </ActionGuard>
      </div>

      <DataTable
        columns={columns}
        rows={users}
        searchableKeys={['name', 'phone', 'village', 'role']}
        renderActions={(row) => (
          <ActionGuard module="users" action="update">
            <Button
              variant="outline"
              size="sm"
              disabled={updateMutation.isPending}
              onClick={() => updateMutation.mutate({ id: row.id, payload: { is_active: !row.is_active } })}
            >
              {row.is_active ? t('admin.deactivate') : t('admin.activate')}
            </Button>
          </ActionGuard>
        )}
      />

      <FormDialog
        open={open}
        title={t('admin.addUser')}
        onClose={() => setOpen(false)}
        submitting={createMutation.isPending}
        onSubmit={() => createMutation.mutate(form)}
      >
        <div>
          <label className="mb-1 block text-xs font-medium">Name</label>
          <Input value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} required />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="mb-1 block text-xs font-medium">Phone</label>
            <Input
              maxLength={10}
              value={form.phone}
              onChange={(e) => setForm((f) => ({ ...f, phone: e.target.value.replace(/\D/g, '') }))}
              required
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Role</label>
            <select
              value={form.role}
              onChange={(e) => setForm((f) => ({ ...f, role: e.target.value }))}
              className="focus-ring h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
            >
              {ROLES.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="mb-1 block text-xs font-medium">Village</label>
            <Input value={form.village} onChange={(e) => setForm((f) => ({ ...f, village: e.target.value }))} />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Password / PIN</label>
            <Input value={form.password} onChange={(e) => setForm((f) => ({ ...f, password: e.target.value }))} required />
          </div>
        </div>
      </FormDialog>
    </div>
  );
}
