import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Pencil, Plus, Settings, Trash2 } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { API_PATHS } from '@/api/config';
import { useApiQuery } from '@/hooks/useApiQuery';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { formatINR } from '@/lib/format';
import { machineName, unitName, villageName } from '@/lib/names';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { DataTable } from '@/components/shared/DataTable';
import { FormDialog } from '@/components/shared/FormDialog';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';

const UNITS = ['hour', 'acre', 'day'];

const TABS = {
  types: {
    label: 'admin.tabTypes',
    path: API_PATHS.machineTypes,
    queryKey: 'machine-types',
    columns: ['name', 'unit', 'rate', 'service_interval_hours', 'needs_tractor', 'is_small_tool'],
    inputs: [
      { name: 'name', required: true },
      { name: 'unit', options: UNITS },
      { name: 'rate', number: true, min: 0.01, required: true },
      { name: 'service_interval_hours', number: true, min: 0.01 },
      { name: 'needs_tractor', checkbox: true },
      { name: 'is_small_tool', checkbox: true },
    ],
  },
  machines: {
    label: 'admin.tabMachines',
    path: API_PATHS.machines,
    queryKey: 'machines',
    columns: ['code', 'type_id', 'status', 'engine_hours', 'service_due_at_hours'],
    inputs: [
      { name: 'code', required: true },
      { name: 'type_id', options: 'types', number: true, required: true },
      { name: 'engine_hours', number: true, min: 0, required: true },
      { name: 'service_due_at_hours', number: true, min: 0 },
    ],
  },
  villages: {
    label: 'admin.tabVillages',
    path: API_PATHS.villages,
    queryKey: 'villages',
    columns: ['name', 'district', 'bigha_to_acre'],
    inputs: [
      { name: 'name', required: true },
      { name: 'district', required: true },
      { name: 'bigha_to_acre', number: true, min: 0.0001, step: 0.0001, required: true },
    ],
  },
};

function emptyForm(inputs, types) {
  return Object.fromEntries(
    inputs.map((input) => {
      if (input.checkbox) return [input.name, false];
      if (input.options === 'types') return [input.name, types[0]?.id ?? ''];
      return [input.name, input.options ? input.options[0] : ''];
    })
  );
}

function toPayload(inputs, form, before) {
  const entries = inputs.map((input) => {
    const raw = form[input.name];
    if (input.checkbox) return [input.name, Boolean(raw)];
    const value = typeof raw === 'string' ? raw.trim() : raw;
    if (value === '') return [input.name, null];
    return [input.name, input.number ? Number(value) : value];
  });
  return Object.fromEntries(entries.filter(([name, value]) => !before || value !== before[name]));
}

export function SetupPage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState('types');
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(null);

  const current = TABS[tab];
  const { data: types = [] } = useApiQuery({ queryKey: ['machine-types'], path: API_PATHS.machineTypes });
  const { data: rows = [], isLoading, isError, error, refetch } = useApiQuery({
    queryKey: [current.queryKey],
    path: current.path,
  });

  const showError = (err) => {
    if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
  };
  const refresh = (message) => {
    [
      'machine-types', 'machines', 'villages', 'tools',
      'availability', 'bookings', 'farmers', 'fields',
      'owner-report', 'admin-users', 'audit-logs', 'system-status',
    ].forEach((key) => queryClient.invalidateQueries({ queryKey: [key] }));
    pushToast({ variant: 'success', title: message });
  };

  const saveMutation = useMutation({
    mutationFn: () => {
      const body = toPayload(current.inputs, form, editing);
      if (editing && Object.keys(body).length === 0) return Promise.resolve(null);
      return editing
        ? apiRequest(`${current.path}/${editing.id}`, { method: 'PATCH', body })
        : apiRequest(current.path, { method: 'POST', body });
    },
    onSuccess: (res) => {
      if (res !== null) refresh(t('admin.saved'));
      setForm(null);
    },
    onError: showError,
  });

  const removeMutation = useMutation({
    mutationFn: (id) => apiRequest(`${current.path}/${id}`, { method: 'DELETE' }),
    onSuccess: () => refresh(t('admin.removed')),
    onError: showError,
  });

  const openForm = (row) => {
    setEditing(row);
    setForm(
      row
        ? Object.fromEntries(current.inputs.map((input) => [input.name, row[input.name] ?? '']))
        : emptyForm(current.inputs, types)
    );
  };

  const columns = current.columns.map((key) => ({
    key,
    header: t(`admin.fields.${key}`),
    render: (row) => {
      if (key === 'rate') return formatINR(row.rate);
      if (key === 'unit') return unitName(row.unit, lang);
      if (key === 'name' && tab === 'types') return machineName(row.name, lang);
      if (key === 'name' && tab === 'villages') return villageName(row.name, lang);
      if (key === 'status') {
        return (
          <div className="flex items-center gap-1.5">
            <StatusBadge status={row.status} />
            {row.service_warning && row.status !== 'in_repair' && (
              <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800 dark:bg-amber-950/60 dark:text-amber-300">
                !
              </span>
            )}
          </div>
        );
      }
      if (key === 'type_id') return machineName(row.type_name, lang);
      if (key === 'needs_tractor' || key === 'is_small_tool') return row[key] ? '✓' : '—';
      return row[key] ?? '—';
    },
  }));

  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            <Settings className="h-6 w-6 text-emerald-600" />
            {t('admin.setupTitle')}
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('admin.setupSubtitle')}</p>
        </div>
        <ActionGuard module="machines" action="create" requireAllScope>
          <Button onClick={() => openForm(null)}>
            <Plus className="h-4 w-4" />
            {t('admin.add')}
          </Button>
        </ActionGuard>
      </div>

      <div className="flex flex-wrap gap-2">
        {Object.entries(TABS).map(([key, item]) => (
          <button
            key={key}
            type="button"
            onClick={() => setTab(key)}
            className={`cursor-pointer rounded-full px-4 py-1.5 text-xs font-semibold transition ${
              tab === key
                ? 'bg-emerald-600 text-white'
                : 'bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50 dark:bg-slate-900 dark:text-slate-300 dark:ring-slate-700'
            }`}
          >
            {t(item.label)}
          </button>
        ))}
      </div>

      <DataTable
        key={tab}
        columns={columns}
        rows={rows}
        loading={isLoading}
        pageSize={10}
        searchableKeys={['name', 'code', 'type_name', 'district']}
        renderActions={(row) => (
          <>
            <ActionGuard module="machines" action="create" requireAllScope>
              <Button variant="ghost" size="icon" aria-label={t('admin.edit')} onClick={() => openForm(row)}>
                <Pencil className="h-4 w-4" />
              </Button>
            </ActionGuard>
            <ActionGuard module="machines" action="delete" requireAllScope>
              <Button
                variant="ghost"
                size="icon"
                aria-label={t('admin.remove')}
                disabled={removeMutation.isPending}
                onClick={() => window.confirm(t('admin.confirmRemove')) && removeMutation.mutate(row.id)}
              >
                <Trash2 className="h-4 w-4 text-red-600" />
              </Button>
            </ActionGuard>
          </>
        )}
      />

      <FormDialog
        open={Boolean(form)}
        title={editing ? `${t('admin.edit')} — ${editing.code || editing.name}` : t('admin.add')}
        onClose={() => setForm(null)}
        onSubmit={() => saveMutation.mutate()}
        submitting={saveMutation.isPending}
      >
        {form &&
          current.inputs.map((input) => {
            const id = `setup-${input.name}`;
            const change = (value) => setForm((f) => ({ ...f, [input.name]: value }));
            const options =
              input.options === 'types' ? types.map((type) => [type.id, type.name]) : input.options?.map((o) => [o, o]);
            return (
              <div key={input.name} className={input.checkbox ? 'flex items-center gap-2' : ''}>
                {input.checkbox && (
                  <input
                    id={id}
                    type="checkbox"
                    checked={Boolean(form[input.name])}
                    onChange={(e) => change(e.target.checked)}
                  />
                )}
                <label htmlFor={id} className={input.checkbox ? 'text-xs font-medium' : 'mb-1 block text-xs font-medium'}>
                  {t(`admin.fields.${input.name}`)}
                </label>
                {options && (
                  <select
                    id={id}
                    value={form[input.name]}
                    onChange={(e) => change(e.target.value)}
                    required={input.required}
                    className="focus-ring h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
                  >
                    {input.options === 'types' && <option value="">—</option>}
                    {options.map(([value, label]) => (
                      <option key={value} value={value}>
                        {label}
                      </option>
                    ))}
                  </select>
                )}
                {!options && !input.checkbox && (
                  <Input
                    id={id}
                    type={input.number ? 'number' : 'text'}
                    min={input.min}
                    step={input.number ? input.step || 0.01 : undefined}
                    value={form[input.name]}
                    onChange={(e) => change(e.target.value)}
                    required={input.required}
                  />
                )}
              </div>
            );
          })}
      </FormDialog>
    </div>
  );
}
