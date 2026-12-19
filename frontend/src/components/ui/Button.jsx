import { forwardRef } from 'react';
import { cn } from '@/lib/utils';

const VARIANT_CLASSES = {
  default: 'bg-emerald-600 text-white hover:bg-emerald-700 active:bg-emerald-800 shadow-sm',
  secondary: 'bg-slate-100 text-slate-900 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-100 dark:hover:bg-slate-700',
  outline: 'border border-slate-300 bg-transparent text-slate-800 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-100 dark:hover:bg-slate-800',
  ghost: 'bg-transparent text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800',
  warning: 'bg-amber-500 text-white hover:bg-amber-600 shadow-sm',
  danger: 'bg-red-600 text-white hover:bg-red-700 shadow-sm',
};

const SIZE_CLASSES = {
  sm: 'h-8 px-3 text-xs rounded-lg',
  md: 'h-10 px-4 text-sm rounded-lg',
  lg: 'h-12 px-5 text-base rounded-xl', // 48px touch target for mobile Operator & Farmer screens
  icon: 'h-9 w-9 rounded-lg',
};

// Reusable button component matching shadcn/ui conventions with emerald accent.
export const Button = forwardRef(function Button(
  { className, variant = 'default', size = 'md', type = 'button', ...props },
  ref
) {
  return (
    <button
      ref={ref}
      type={type}
      className={cn(
        'focus-ring inline-flex cursor-pointer items-center justify-center gap-2 font-medium transition-colors disabled:pointer-events-none disabled:opacity-50',
        VARIANT_CLASSES[variant] || VARIANT_CLASSES.default,
        SIZE_CLASSES[size] || SIZE_CLASSES.md,
        className
      )}
      {...props}
    />
  );
});
