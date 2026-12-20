import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { MapPin, Pencil, Plus, Trash2 } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { createField, deleteField, updateField } from '@/api/farmer';
import { useApiQuery } from '@/hooks/useApiQuery';
import { usePermissions } from '@/hooks/usePermissions';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { villageName } from '@/lib/names';
import { formatISTDate } from '@/lib/format';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { ShowMoreList } from '@/components/shared/ShowMoreList';
import { FormDialog } from '@/components/shared/FormDialog';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

const EMPTY_FORM = { farmer_id: '', name: '', village_id: '', unit: 'bigha', size: '' };

// Screen for managing saved farm fields; users enter bigha or acres and the API saves in acres.
export function FieldsPage() {
  const { t, lang } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();
  const { can, isAllScope } = usePermissions();

  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingField, setEditingField] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);

  const { data: fields = [], isLoading, isError, error, refetch } = useApiQuery({
    queryKey: ['fields'],
    path: API_PATHS.fields,
  });
  const allScope = isAllScope('fields');
  const { data: farmers = [] } = useApiQuery({
    queryKey: ['farmers'],
    path: API_PATHS.farmers,
    enabled: allScope && can('farmers', 'read') && isAllScope('farmers'),
  });
  const { data: villages = [] } = useApiQuery({
    queryKey: ['villages'],
    path: API_PATHS.villages,
    staleTime: 5 * 60 * 1000,
  });

  const saveMutation = useMutation({
    mutationFn: (payload) =>
      editingField ? updateField(editingField.id, payload) : createField(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['fields'] });
      queryClient.invalidateQueries({ queryKey: ['availability'] });
      queryClient.invalidateQueries({ queryKey: ['bookings'] });
      pushToast({ variant: 'success', title: t('fields.savedToast') });
      setDialogOpen(false);
      setEditingField(null);
      setForm(EMPTY_FORM);
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: deleteField,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['fields'] });
      queryClient.invalidateQueries({ queryKey: ['availability'] });
      pushToast({ variant: 'success', title: t('fields.deletedToast') });
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  const openCreate = () => {
    setEditingField(null);
    setForm({ ...EMPTY_FORM, village_id: String(villages[0]?.id || '') });
    setDialogOpen(true);
  };

  const openEdit = (field) => {
    setEditingField(field);
    setForm({
      name: field.name,
      village_id: String(field.village_id),
      unit: 'acre',
      size: String(field.acres),
    });
    setDialogOpen(true);
  };

  const handleSubmit = () => {
    saveMutation.mutate({
      name: form.name.trim(),
      village_id: Number(form.village_id),
      unit: form.unit,
      size: Number(form.size),
      ...(allScope && !editingField ? { farmer_id: Number(form.farmer_id) } : {}),
    });
  };

  const handleDelete = (field) => {
    if (window.confirm(t('fields.confirmDelete'))) {
      deleteMutation.mutate(field.id);
    }
  };

  if (isLoading) return <PageSkeleton />;
  if (isError) return <NetworkErrorState message={error?.message} onRetry={() => refetch()} />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">{t('fields.title')}</h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('fields.subtitle')}</p>
        </div>
        <ActionGuard module="fields" action="create">
          <Button size="lg" onClick={openCreate}>
            <Plus className="h-5 w-5" />
            {t('fields.addField')}
          </Button>
        </ActionGuard>
      </div>

      {fields.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-400">
              <MapPin className="h-6 w-6" />
            </div>
            <p className="text-base font-semibold text-slate-900 dark:text-slate-100">{t('fields.emptyTitle')}</p>
            <p className="mt-1 max-w-xs text-sm text-slate-500 dark:text-slate-400">{t('fields.emptyDesc')}</p>
            <ActionGuard module="fields" action="create">
              <Button size="lg" className="mt-5" onClick={openCreate}>
                <Plus className="h-5 w-5" />
                {t('fields.addField')}
              </Button>
            </ActionGuard>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <ShowMoreList items={fields} step={24}>{(field) => (
            <Card key={field.id} className="transition hover:border-emerald-300 dark:hover:border-emerald-800">
              <CardContent className="flex h-full flex-col justify-between gap-4 p-5">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h3 className="truncate text-base font-semibold text-slate-900 dark:text-slate-100">
                      {field.name}
                    </h3>
                    <p className="mt-0.5 flex items-center gap-1 text-sm text-slate-600 dark:text-slate-400">
                      <MapPin className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                      {villageName(field.village_name, lang)}
                      {allScope && ` • ${(lang === 'hi' && field.farmer_name_hi) || field.farmer_name}`}
                    </p>
                  </div>
                  <Badge variant="emerald" className="text-sm font-semibold">
                    {field.acres} {t('bookings.acres')}
                  </Badge>
                </div>

                <div className="flex items-center justify-between border-t border-slate-100 pt-3 dark:border-slate-800">
                  <span className="text-[11px] text-slate-500 dark:text-slate-400">
                    {t('fields.savedNote')} • {formatISTDate(field.created_at, lang)}
                  </span>
                  <div className="flex items-center gap-1">
                    <ActionGuard module="fields" action="update">
                      <Button variant="ghost" size="icon" onClick={() => openEdit(field)} aria-label={t('fields.editField')}>
                        <Pencil className="h-4 w-4" />
                      </Button>
                    </ActionGuard>
                    <ActionGuard module="fields" action="delete">
                      <Button
                        variant="ghost"
                        size="icon"
                        disabled={deleteMutation.isPending}
                        onClick={() => handleDelete(field)}
                        aria-label={t('admin.delete')}
                      >
                        <Trash2 className="h-4 w-4 text-red-600" />
                      </Button>
                    </ActionGuard>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}</ShowMoreList>
        </div>
      )}

      <FormDialog
        open={dialogOpen}
        title={editingField ? t('fields.editField') : t('fields.addField')}
        description={t('fields.subtitle')}
        onClose={() => setDialogOpen(false)}
        onSubmit={handleSubmit}
        submitting={saveMutation.isPending}
      >
        {allScope && !editingField && (
          <div>
            <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
              {t('staff.tools.farmer')}
            </label>
            <select
              value={form.farmer_id}
              onChange={(e) => setForm((f) => ({ ...f, farmer_id: e.target.value }))}
              className="focus-ring h-11 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
              required
            >
              <option value="">{t('book.chooseFarmer')}</option>
              {farmers.map((f) => (
                <option key={f.id} value={f.id}>
                  {(lang === 'hi' && f.name_hi) || f.name} — {f.phone}
                </option>
              ))}
            </select>
          </div>
        )}
        <div>
          <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
            {t('fields.fieldName')}
          </label>
          <Input
            className="h-11"
            value={form.name}
            onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
            placeholder={t('fields.fieldNamePlaceholder')}
            required
          />
        </div>

        <div>
          <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
            {t('fields.village')}
          </label>
          <select
            value={form.village_id}
            onChange={(e) => setForm((f) => ({ ...f, village_id: e.target.value }))}
            className="focus-ring h-11 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
            required
          >
            {villages.map((v) => (
              <option key={v.id} value={v.id}>
                {villageName(v.name, lang)} ({v.district})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
            {t('fields.unit')}
          </label>
          <div className="grid grid-cols-2 gap-2">
            {['bigha', 'acre'].map((unit) => (
              <button
                key={unit}
                type="button"
                onClick={() => setForm((f) => ({ ...f, unit }))}
                className={`flex h-12 cursor-pointer items-center justify-center rounded-xl border text-sm font-semibold transition ${
                  form.unit === unit
                    ? 'border-emerald-600 bg-emerald-50 text-emerald-800 dark:bg-emerald-950/70 dark:text-emerald-300'
                    : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300'
                }`}
              >
                {t(`fields.${unit}`)}
              </button>
            ))}
          </div>
        </div>

        <div>
          <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
            {t('fields.area')} ({t(`fields.${form.unit}`)})
          </label>
          <Input
            className="h-11"
            type="number"
            step="0.01"
            min="0.01"
            value={form.size}
            onChange={(e) => setForm((f) => ({ ...f, size: e.target.value }))}
            placeholder={t('fields.areaPlaceholder')}
            required
          />
        </div>
      </FormDialog>
    </div>
  );
}
