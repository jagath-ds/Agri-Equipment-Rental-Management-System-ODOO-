import { cn } from '@/lib/utils';

// Card container for structured content across all roles.
export function Card({ className, children, ...props }) {
  return (
    <div
      className={cn(
        'rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900',
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}

// Card header section with consistent spacing.
export function CardHeader({ className, children, ...props }) {
  return (
    <div className={cn('flex flex-col gap-1 p-5 pb-3', className)} {...props}>
      {children}
    </div>
  );
}

// Card title typography component.
export function CardTitle({ className, children, ...props }) {
  return (
    <h3 className={cn('text-base font-semibold tracking-tight text-slate-900 dark:text-slate-100', className)} {...props}>
      {children}
    </h3>
  );
}

// Card body content container.
export function CardContent({ className, children, ...props }) {
  return (
    <div className={cn('p-5 pt-2', className)} {...props}>
      {children}
    </div>
  );
}
