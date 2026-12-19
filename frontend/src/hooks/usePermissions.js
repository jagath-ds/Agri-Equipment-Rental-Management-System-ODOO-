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
  const readable = new Set(permissions.filter((p) => p.can_read).map((p) => p.module));
  if (readable.has('reports')) return '/dashboard';
  if (readable.has('callbacks')) return '/callbacks';
  if (readable.has('jobs')) return '/jobs';
  if (readable.has('bookings')) return '/bookings';
  if (readable.has('notifications')) return '/notifications';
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
