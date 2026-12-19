import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

// Helper to merge Tailwind CSS classes cleanly without conflicts.
export function cn(...inputs) {
  return twMerge(clsx(inputs));
}
