import { useEffect, useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { completeRepair } from '@/api/staff';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';
import { FormDialog } from '@/components/shared/FormDialog';
import { Input } from '@/components/ui/Input';

export function RepairDoneDialog({ repair, onClose }) {
  const { t } = useI18n();
  const { pushToast } = useToast();
  const queryClient = useQueryClient();
  const [cost, setCost] = useState('');
  const [details, setDetails] = useState('');

  useEffect(() => {
    setCost(repair?.cost ? String(repair.cost) : '');
    setDetails('');
  }, [repair]);

  const mutation = useMutation({
    mutationFn: () =>
      completeRepair(repair.id, {
        ...(cost === '' ? {} : { cost: Number(cost) }),
        ...(details.trim() ? { completion_details: details.trim() } : {}),
      }),
    onSuccess: () => {
      ['machines', 'repairs', 'bookings', 'booking', 'operator-jobs', 'operator-job', 'availability', 'notifications', 'owner-report', 'system-status', 'audit-logs'].forEach((key) =>
        queryClient.invalidateQueries({ queryKey: [key] })
      );
      pushToast({ variant: 'success', title: t('staff.machines.repairCompleted') });
      onClose();
    },
    onError: (err) => {
      if (err.status !== 403) pushToast({ variant: 'error', title: err.message });
    },
  });

  return (
    <FormDialog
      open={Boolean(repair)}
      title={`${t('staff.machines.repairDone')} — ${repair?.machine_code}`}
      description={repair?.issue}
      onClose={onClose}
      onSubmit={() => mutation.mutate()}
      submitLabel={t('staff.machines.repairDone')}
      submitting={mutation.isPending}
    >
      <div>
        <label className="mb-1 block text-xs font-medium">{t('staff.machines.repairCost')}</label>
        <Input type="number" min="0" step="0.01" value={cost} onChange={(e) => setCost(e.target.value)} />
      </div>
      <div>
        <label className="mb-1 block text-xs font-medium">{t('staff.machines.issue')}</label>
        <Input
          value={details}
          onChange={(e) => setDetails(e.target.value)}
          placeholder="Completed"
        />
      </div>
    </FormDialog>
  );
}
