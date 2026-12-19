import { cn } from '@/lib/utils';

// Animated pulse skeleton block for API loading states.
export function Skeleton({ className }) {
  return <div className={cn('animate-pulse rounded-lg bg-slate-200 dark:bg-slate-800', className)} aria-hidden="true" />;
}
