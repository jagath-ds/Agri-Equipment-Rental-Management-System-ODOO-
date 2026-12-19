import { useMemo } from 'react';
import { useMe } from './useMe';

const ACTION_FIELD_MAP = {
  create: 'can_create',
  read: 'can_read',
  update: 'can_update',
  delete: 'can_delete',
};

/**
 * Computes the default landing route purely from the user's readable modules (no role checks).
 * @param {Array<{ module: string, can_read: boolean }>} permissions
 * @returns {string}
 */
export function computeLandingPath(permissions = []) {
  const byModule = new Map(permissions.filter((p) => p.can_read).map((p) => [p.module, p]));
  const hasAll = (mod) => byModule.get(mod)?.scope === 'all';
  if (hasAll('reports')) return '/dashboard';
  if (byModule.has('callbacks')) return '/callbacks';
  if (byModule.has('jobs')) return '/jobs';
  if (byModule.has('bookings')) return '/bookings';
  if (byModule.has('notifications')) return '/notifications';
  if (byModule.has('bills')) return '/bills';
  if (byModule.has('fields')) return '/fields';
  if (hasAll('machines')) return '/machines';
  if (hasAll('tools')) return '/tools';
  if (byModule.has('diesel')) return '/diesel';
  if (byModule.has('repairs')) return '/repairs';
  if (hasAll('users')) return '/admin/users';
  if (hasAll('permissions')) return '/admin/permissions';
  if (hasAll('logs')) return '/admin/logs';
  return '/not-found';
}

// Hook exposing DB permission helpers (can, scopeOf, hasModule, isAllScope) from /api/me.
export function usePermissions() {
  const { data: me } = useMe();
  const permissions = me?.permissions || [];

  const permMap = useMemo(() => {
    const map = {};
    permissions.forEach((row) => {
      map[row.module] = row;
    });
    return map;
  }, [permissions]);

  const can = (module, action = 'read') => {
    const row = permMap[module];
    const field = ACTION_FIELD_MAP[action];
    if (!row || !field) return false;
    return Boolean(row[field]);
  };

  const scopeOf = (module) => permMap[module]?.scope || null;
  const hasModule = (module) => can(module, 'read');
  const isAllScope = (module) => scopeOf(module) === 'all';
  const getRow = (module) => permMap[module] || null;
  const landingPath = computeLandingPath(permissions);

  return { permissions, can, scopeOf, hasModule, isAllScope, getRow, landingPath };
}
