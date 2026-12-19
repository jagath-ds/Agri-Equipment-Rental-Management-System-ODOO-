import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Pencil, Plus, ShieldAlert, Trash2 } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { apiRequest } from '@/api/client';
import { useApiQuery } from '@/hooks/useApiQuery';
import { usePermissions } from '@/hooks/usePermissions';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { formatIST } from '@/lib/format';
import { ActionGuard } from '@/components/shared/ActionGuard';
import { DataTable } from '@/components/shared/DataTable';
import { FormDialog } from '@/components/shared/FormDialog';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { ConflictBanner } from '@/components/feedback/ErrorState';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

// Phase 1 placeholder screen proving dynamic permissions, shared components, and 401/403/404/409 handling.
export function PhasePlaceholderPage({ titleKey, module, phase }) {
  const { t, lang } = useI18n();
  const navigate = useNavigate();
  const { pushToast } = useToast();
  const { getRow, can } = usePermissions();
  const [conflictError, setConflictError] = useState(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [cropNote, setCropNote] = useState('');

  const permRow = getRow(module);

  const showBookingsPreview = module === 'bookings' && can('bookings', 'read');
  const { data: previewRows = [], isLoading: previewLoading } = useApiQuery({
    queryKey: ['bookings-preview'],
    path: API_PATHS.bookings,
    enabled: showBookingsPreview,
  });

  const triggerError = async (code) => {
    try {
      await apiRequest(`/api/debug/error/${code}`);
    } catch (err) {
      if (code === 409) setConflictError(err);
      if (code === 404) navigate('/not-found', { state: { message: err.message } });
      // 401 and 403 are handled globally by ApiErrorBridge
    }
  };

  const columns = [
    { key: 'queue_no', header: '#', render: (r) => `#${r.queue_no}` },
    { key: 'farmer_name', header: lang === 'hi' ? 'किसान' : 'Farmer' },
    { key: 'village', header: lang === 'hi' ? 'गाँव' : 'Village' },
    { key: 'machine_code', header: lang === 'hi' ? 'मशीन' : 'Machine' },
    { key: 'crop', header: lang === 'hi' ? 'फसल' : 'Crop' },
    { key: 'start_at', header: 'IST', render: (r) => formatIST(r.start_at, lang) },
    { key: 'job_code', header: lang === 'hi' ? 'कोड' : 'Job Code', render: (r) => <span className="font-mono font-semibold">{r.job_code}</span> },
    { key: 'status', header: lang === 'hi' ? 'स्थिति' : 'Status', render: (r) => <StatusBadge status={r.status} /> },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">{t(titleKey)}</h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('phase.desc', { phase })}</p>
        </div>
        <Badge variant="amber">{t('phase.badge', { phase })}</Badge>
      </div>

      {conflictError && (
        <ConflictBanner
          error={conflictError}
          onDismiss={() => setConflictError(null)}
          onSelectSlot={(slot) => {
            pushToast({ variant: 'success', title: t('errors.409UseSlot'), description: slot.machine_code });
            setConflictError(null);
          }}
        />
      )}

      {permRow && (
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">{t('phase.permSummary')} ({module})</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-wrap items-center gap-2">
            <Badge variant={permRow.can_create ? 'emerald' : 'default'}>C: {permRow.can_create ? 'ON' : 'OFF'}</Badge>
            <Badge variant={permRow.can_read ? 'emerald' : 'default'}>R: {permRow.can_read ? 'ON' : 'OFF'}</Badge>
            <Badge variant={permRow.can_update ? 'emerald' : 'default'}>U: {permRow.can_update ? 'ON' : 'OFF'}</Badge>
            <Badge variant={permRow.can_delete ? 'emerald' : 'default'}>D: {permRow.can_delete ? 'ON' : 'OFF'}</Badge>
            <Badge variant={permRow.scope === 'all' ? 'blue' : 'amber'}>
              {t('phase.scope')}: {permRow.scope}
            </Badge>
          </CardContent>
        </Card>
      )}

      {showBookingsPreview && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">{t('phase.previewTitle')}</h2>
            <ActionGuard module="bookings" action="create">
              <Button size="sm" onClick={() => setDialogOpen(true)}>
                <Plus className="h-4 w-4" />
                {t('phase.addBooking')}
              </Button>
            </ActionGuard>
          </div>

          <DataTable
            columns={columns}
            rows={previewRows}
            loading={previewLoading}
            searchableKeys={['farmer_name', 'village', 'machine_code', 'crop']}
            filterField="status"
            filterOptions={[
              { value: 'booked', label: t('status.booked') },
              { value: 'in_progress', label: t('status.in_progress') },
              { value: 'done', label: t('status.done') },
            ]}
            renderActions={() => (
              <>
                <ActionGuard module="bookings" action="update">
                  <Button variant="ghost" size="icon" title={t('phase.editBooking')} onClick={() => setDialogOpen(true)}>
                    <Pencil className="h-4 w-4" />
                  </Button>
                </ActionGuard>
                <ActionGuard module="bookings" action="delete">
                  <Button
                    variant="ghost"
                    size="icon"
                    title={t('phase.deleteBooking')}
                    onClick={() => triggerError(403)}
                  >
                    <Trash2 className="h-4 w-4 text-red-600" />
                  </Button>
                </ActionGuard>
              </>
            )}
          />

          <FormDialog
            open={dialogOpen}
            title={t('phase.demoDialogTitle')}
            onClose={() => setDialogOpen(false)}
            onSubmit={() => {
              pushToast({ variant: 'success', title: t('phase.demoDialogSaved') });
              setCropNote('');
              setDialogOpen(false);
            }}
          >
            <div>
              <label className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                {lang === 'hi' ? 'फसल / नोट' : 'Crop / Note'}
              </label>
              <Input value={cropNote} onChange={(e) => setCropNote(e.target.value)} placeholder="Wheat, 3 acres" />
            </div>
          </FormDialog>
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-sm">
            <ShieldAlert className="h-4 w-4 text-amber-500" />
            {t('phase.testErrors')}
          </CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" onClick={() => triggerError(403)}>
            {t('phase.test403')}
          </Button>
          <Button variant="outline" size="sm" onClick={() => triggerError(404)}>
            {t('phase.test404')}
          </Button>
          <Button variant="outline" size="sm" onClick={() => triggerError(409)}>
            {t('phase.test409')}
          </Button>
          <Button variant="danger" size="sm" onClick={() => triggerError(401)}>
            {t('phase.test401')}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
