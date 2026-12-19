import { useState } from 'react';
import { Activity, Bell, MessageSquare, ScrollText } from 'lucide-react';
import { API_PATHS } from '@/api/config';
import { useApiQuery } from '@/hooks/useApiQuery';
import { usePermissions } from '@/hooks/usePermissions';
import { useI18n } from '@/i18n';
import { formatIST } from '@/lib/format';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { DataTable } from '@/components/shared/DataTable';
import { FormDialog } from '@/components/shared/FormDialog';
import { StatusBadge } from '@/components/shared/StatusBadge';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent } from '@/components/ui/Card';

// Unified Admin/Staff Logs Viewer: System Status, SMS Log (sms_messages), In-App Notifications, and Audit Logs.
export function LogsViewerPage() {
  const { t, lang } = useI18n();
  const { can, isAllScope } = usePermissions();
  const canReadAllNotifs = can('notifications', 'read') && isAllScope('notifications');
  const [tab, setTab] = useState('sms');
  const [selectedNotif, setSelectedNotif] = useState(null);

  const { data: status, isError: statusError, error: statusErr, refetch: refetchStatus } = useApiQuery({
    queryKey: ['system-status'],
    path: API_PATHS.systemStatus,
    refetchInterval: 10000,
  });
  const { data: smsRows = [], isLoading: smsLoading, isError: smsError, error: smsErr, refetch: refetchSms } = useApiQuery({
    queryKey: ['sms-messages'],
    path: API_PATHS.smsMessages,
    refetchInterval: 8000,
  });
  const { data: notifRows = [], isLoading: notifLoading, isError: notifError, error: notifErr, refetch: refetchNotif } = useApiQuery({
    queryKey: ['notifications'],
    path: API_PATHS.notifications,
    enabled: canReadAllNotifs,
    refetchInterval: 8000,
  });
  const { data: auditRows = [], isLoading: auditLoading, isError: auditError, error: auditErr, refetch: refetchAudit } = useApiQuery({
    queryKey: ['audit-logs'],
    path: API_PATHS.auditLogs,
  });

  const smsColumns = [
    {
      key: 'direction',
      header: 'Dir',
      render: (r) => <Badge variant={r.direction === 'in' ? 'blue' : 'emerald'}>{r.direction.toUpperCase()}</Badge>,
    },
    { key: 'user_name', header: 'User' },
    { key: 'phone', header: 'Phone', render: (r) => <span className="font-mono">+91 {r.phone}</span> },
    { key: 'text', header: 'SMS Text', render: (r) => <span className="block max-w-md truncate">{r.text}</span> },
    { key: 'status', header: 'Status', render: (r) => <StatusBadge status={r.status} /> },
    { key: 'error', header: 'Error', render: (r) => (r.error ? <span className="block max-w-xs truncate text-xs text-red-600">{r.error}</span> : '—') },
    { key: 'created_at', header: 'IST', render: (r) => formatIST(r.created_at, lang) },
  ];

  const notifColumns = [
    { key: 'type', header: 'Type', render: (r) => <Badge variant="outline">{t(`notifications.types.${r.type}`, { defaultValue: r.type })}</Badge> },
    { key: 'user_id', header: 'User ID' },
    { key: 'booking_id', header: 'Booking', render: (r) => (r.booking_id ? `#${r.booking_id}` : '—') },
    { key: 'text_hi', header: 'Hindi Preview', render: (r) => <span className="block max-w-xs truncate">{r.text_hi}</span> },
    { key: 'response', header: 'Reply', render: (r) => (r.response ? <StatusBadge status={r.response} /> : '—') },
    { key: 'created_at', header: 'IST', render: (r) => formatIST(r.created_at, lang) },
  ];

  const auditColumns = [
    { key: 'user_name', header: 'User' },
    { key: 'module', header: 'Module', render: (r) => <span className="font-mono text-xs">{r.module}</span> },
    { key: 'action', header: 'Action', render: (r) => <Badge variant="outline">{r.action}</Badge> },
    {
      key: 'details',
      header: 'Details',
      render: (r) => (
        <span className="block max-w-md truncate">
          {r.details && typeof r.details === 'object' ? JSON.stringify(r.details) : r.details || '—'}
        </span>
      ),
    },
    { key: 'created_at', header: 'IST', render: (r) => formatIST(r.created_at, lang) },
  ];

  return (
    <div className="space-y-5">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
          <ScrollText className="h-6 w-6 text-emerald-600" />
          {t('admin.logsTitle')}
        </h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t('admin.logsSubtitle')}</p>
      </div>

      {/* System Status strip */}
      {statusError && <NetworkErrorState message={statusErr?.message} onRetry={() => refetchStatus()} />}
      {status && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
          <Card className={!status.db_connected ? 'border-red-300 dark:border-red-900' : ''}>
            <CardContent className="p-3.5">
              <p className="text-[11px] text-slate-500 uppercase">Database</p>
              <p
                className={`mt-1 flex items-center gap-1.5 text-sm font-bold ${
                  status.db_connected ? 'text-emerald-700' : 'text-red-700'
                }`}
              >
                <Activity className="h-4 w-4" />
                {status.db_connected ? t('admin.dbOk') : t('errors.networkTitle')}
              </p>
            </CardContent>
          </Card>
          <Card><CardContent className="p-3.5"><p className="text-[11px] text-slate-500 uppercase">Users</p><p className="mt-1 text-lg font-bold">{status.users_count}</p></CardContent></Card>
          <Card><CardContent className="p-3.5"><p className="text-[11px] text-slate-500 uppercase">Bookings Today</p><p className="mt-1 text-lg font-bold">{status.bookings_today}</p></CardContent></Card>
          <Card><CardContent className="p-3.5"><p className="text-[11px] text-slate-500 uppercase">In Repair</p><p className="mt-1 text-lg font-bold text-amber-700">{status.machines_in_repair}</p></CardContent></Card>
          <Card><CardContent className="p-3.5"><p className="text-[11px] text-slate-500 uppercase">{t('nav.modules.callbacks')}</p><p className="mt-1 text-lg font-bold">{status.open_callbacks ?? 0}</p></CardContent></Card>
          <Card className={status.failed_sms_count > 0 ? 'border-red-200 dark:border-red-900' : ''}>
            <CardContent className="p-3.5"><p className="text-[11px] text-slate-500 uppercase">{t('admin.failedSms')}</p><p className="mt-1 text-lg font-bold text-red-700">{status.failed_sms_count}</p></CardContent>
          </Card>
        </div>
      )}

      {/* Tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          { key: 'sms', label: t('admin.tabSms'), icon: MessageSquare },
          ...(canReadAllNotifs ? [{ key: 'notifs', label: t('admin.tabNotifs'), icon: Bell }] : []),
          { key: 'audit', label: t('admin.tabAudit'), icon: ScrollText },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.key}
              type="button"
              onClick={() => setTab(item.key)}
              className={`inline-flex cursor-pointer items-center gap-1.5 rounded-full px-4 py-1.5 text-xs font-semibold transition ${
                tab === item.key
                  ? 'bg-emerald-600 text-white'
                  : 'bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50 dark:bg-slate-900 dark:text-slate-300 dark:ring-slate-700'
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {item.label}
            </button>
          );
        })}
      </div>

      {tab === 'sms' &&
        (smsError ? (
          <NetworkErrorState message={smsErr?.message} onRetry={() => refetchSms()} />
        ) : (
          <DataTable
            columns={smsColumns}
            rows={smsRows}
            loading={smsLoading}
            searchableKeys={['user_name', 'phone', 'text', 'error']}
            filterField="status"
            filterOptions={[
              { value: 'sent', label: t('status.sent') },
              { value: 'failed', label: t('status.failed') },
              { value: 'received', label: t('status.received') },
            ]}
          />
        ))}

      {tab === 'notifs' &&
        canReadAllNotifs &&
        (notifError ? (
          <NetworkErrorState message={notifErr?.message} onRetry={() => refetchNotif()} />
        ) : (
          <DataTable
            columns={notifColumns}
            rows={notifRows}
            loading={notifLoading}
            searchableKeys={['text_hi', 'text_en', 'type']}
            filterField="type"
            filterOptions={['confirm', 'bill', 'rain', 'repair', 'breakdown', 'service', 'change', 'straw_reaper', 'reminder', 'custom'].map((v) => ({
              value: v,
              label: t(`notifications.types.${v}`, { defaultValue: v }),
            }))}
            onRowClick={(row) => setSelectedNotif(row)}
          />
        ))}

      {tab === 'audit' &&
        (auditError ? (
          <NetworkErrorState message={auditErr?.message} onRetry={() => refetchAudit()} />
        ) : (
          <DataTable
            columns={auditColumns}
            rows={auditRows}
            loading={auditLoading}
            searchableKeys={['user_name', 'module', 'action', 'details']}
          />
        ))}

      {/* Detail modal for full Hindi + English notification text */}
      <FormDialog
        open={Boolean(selectedNotif)}
        title={`Notification #${selectedNotif?.id || ''}`}
        onClose={() => setSelectedNotif(null)}
        submitLabel="Close"
        onSubmit={() => setSelectedNotif(null)}
      >
        {selectedNotif && (
          <div className="space-y-3 text-sm">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="outline">{selectedNotif.type}</Badge>
              {selectedNotif.booking_id && <Badge variant="blue">Booking #{selectedNotif.booking_id}</Badge>}
              {selectedNotif.response && <StatusBadge status={selectedNotif.response} />}
            </div>
            <div className="rounded-xl bg-emerald-50 p-3 dark:bg-emerald-950/40">
              <p className="mb-1 text-[11px] font-semibold text-emerald-700 uppercase">हिन्दी</p>
              <p>{selectedNotif.text_hi}</p>
            </div>
            <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800/60">
              <p className="mb-1 text-[11px] font-semibold text-slate-500 uppercase">English</p>
              <p>{selectedNotif.text_en}</p>
            </div>
          </div>
        )}
      </FormDialog>
    </div>
  );
}
