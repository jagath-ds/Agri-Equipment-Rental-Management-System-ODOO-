import { cn } from '@/lib/utils';

const BADGE_CLASSES = {
  default: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300',
  emerald: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300',
  amber: 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300',
  red: 'bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-300',
  blue: 'bg-sky-100 text-sky-800 dark:bg-sky-950 dark:text-sky-300',
  outline: 'border border-slate-300 text-slate-700 dark:border-slate-700 dark:text-slate-300',
};

// Small semantic pill badge component.
export function Badge({ className, variant = 'default', children, ...props }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium whitespace-nowrap',
        BADGE_CLASSES[variant] || BADGE_CLASSES.default,
        className
      )}
      {...props}
    >
      {children}
    </span>
  );
}
