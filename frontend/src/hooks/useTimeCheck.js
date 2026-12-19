import { useQuery } from '@tanstack/react-query';
import { checkTime, fetchFreeTimes } from '@/api/farmer';
import { useI18n } from '@/i18n';

export const OPENS_AT = '06:00';
export const CLOSES_AT = '19:30';
const MIN_MINUTES = 30;

function toMinutes(time) {
  const [hours, minutes] = time.split(':').map(Number);
  return hours * 60 + minutes;
}

function findProblem({ start, end }) {
  if (!start || !end) return null;
  if (toMinutes(start) < toMinutes(OPENS_AT) || toMinutes(end) > toMinutes(CLOSES_AT)) return 'book.outsideHours';
  if (toMinutes(end) <= toMinutes(start)) return 'book.endBeforeStart';
  if (toMinutes(end) - toMinutes(start) < MIN_MINUTES) return 'book.tooShort';
  return null;
}

export function useTimeCheck({ machineTypeId, fieldId, bookingId, value }) {
  const { t } = useI18n();
  const { date, start, end } = value;
  const problem = findProblem(value);
  const isComplete = Boolean(machineTypeId && fieldId && date && start && end) && !problem;
  const startAt = `${date}T${start}:00+05:30`;
  const endAt = `${date}T${end}:00+05:30`;
  const common = { machine_type_id: machineTypeId, field_id: fieldId, booking_id: bookingId };

  const day = useQuery({
    queryKey: ['availability', 'day', machineTypeId, fieldId, bookingId, date],
    queryFn: () => fetchFreeTimes({ ...common, date }),
    enabled: Boolean(machineTypeId && fieldId && date),
    refetchInterval: 8000,
  });
  const check = useQuery({
    queryKey: ['availability', 'check', machineTypeId, fieldId, bookingId, startAt, endAt],
    queryFn: () => checkTime({ ...common, start_at: startAt, end_at: endAt }),
    enabled: isComplete,
    refetchInterval: 8000,
  });

  return {
    day,
    check,
    problem: problem ? t(problem) : check.error?.message || null,
    isFree: isComplete && Boolean(check.data?.available),
    startAt,
    endAt,
  };
}
