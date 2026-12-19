import { useI18n } from '@/i18n';
import { Badge } from '@/components/ui/Badge';

const STATUS_VARIANT = {
  booked: 'blue',
  available: 'emerald',
  done: 'emerald',
  paid: 'emerald',
  closed: 'emerald',
  sent: 'emerald',
  received: 'blue',
  read: 'emerald',
  replied: 'emerald',
  keep: 'emerald',
  in_progress: 'amber',
  paused: 'amber',
  busy: 'amber',
  service_due: 'amber',
  partly_paid: 'amber',
  open: 'amber',
  pending: 'amber',
  reschedule: 'amber',
  in_repair: 'red',
  unpaid: 'red',
  failed: 'red',
  cancelled: 'red',
  cancel: 'red',
};

// Consistent status badge across every role using semantic emerald, amber, sky, and red tones.
export function StatusBadge({ status, className }) {
  const { t } = useI18n();
  if (!status) return null;
  const key = String(status).toLowerCase();
  const variant = STATUS_VARIANT[key] || 'default';
  const label = t(`status.${key}`, { defaultValue: key.replace(/_/g, ' ') });

  return (
    <Badge variant={variant} className={className}>
      {label}
    </Badge>
  );
}
