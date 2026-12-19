import { usePermissions } from '@/hooks/usePermissions';

// Conditionally renders children (Add/Edit/Delete buttons) only if DB permissions allow the action.
export function ActionGuard({ module, action = 'create', requireAllScope = false, fallback = null, children }) {
  const { can, isAllScope } = usePermissions();
  if (!can(module, action)) return fallback;
  if (requireAllScope && !isAllScope(module)) return fallback;
  return children;
}
