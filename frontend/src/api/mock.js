// Mock API router & v4 fixtures used strictly when VITE_USE_MOCK=true.
import { API_PATHS } from './config';

/**
 * @typedef {Object} PermissionRow
 * @property {string} module
 * @property {boolean} can_create
 * @property {boolean} can_read
 * @property {boolean} can_update
 * @property {boolean} can_delete
 * @property {'all' | 'own'} scope
 */

/**
 * @typedef {Object} MeResponse
 * @property {{ id: number, name: string, name_hi: string, phone: string, village?: string, preferred_lang: 'en' | 'hi', is_active: boolean }} user
 * @property {{ id: number, name: string }} role
 * @property {PermissionRow[]} permissions
 */

const ALL_MODULES = [
  'bookings',
  'fields',
  'farmers',
  'callbacks',
  'machines',
  'tools',
  'jobs',
  'diesel',
  'repairs',
  'bills',
  'payments',
  'notifications',
  'finances',
  'reports',
  'users',
  'permissions',
  'logs',
];

function p(module, c, r, u, d, scope = 'all') {
  return {
    module,
    can_create: Boolean(c),
    can_read: Boolean(r),
    can_update: Boolean(u),
    can_delete: Boolean(d),
    scope,
  };
}

/** @type {Record<string, { password: string, me: MeResponse }>} */
const MOCK_USERS = {
  '9826000001': {
    password: 'password',
    me: {
      user: {
        id: 1,
        name: 'Rajesh Tiwari',
        name_hi: 'राजेश तिवारी',
        phone: '9826000001',
        village: 'Depalpur',
        preferred_lang: 'en',
        is_active: true,
      },
      role: { id: 1, name: 'admin' },
      permissions: ALL_MODULES.map((m) => p(m, 1, 1, 1, 1, 'all')),
    },
  },
  '9826000002': {
    password: 'password',
    me: {
      user: {
        id: 2,
        name: 'Virendra Chouhan',
        name_hi: 'वीरेंद्र चौहान',
        phone: '9826000002',
        village: 'Indore',
        preferred_lang: 'en',
        is_active: true,
      },
      role: { id: 2, name: 'owner' },
      permissions: [
        p('reports', 0, 1, 0, 0, 'all'),
        p('finances', 1, 1, 1, 0, 'all'),
        p('machines', 0, 1, 0, 0, 'all'),
        p('repairs', 1, 1, 1, 0, 'all'),
        p('diesel', 0, 1, 0, 0, 'all'),
        p('tools', 0, 1, 0, 0, 'all'),
        p('bills', 0, 1, 0, 0, 'all'),
        p('payments', 0, 1, 0, 0, 'all'),
        p('bookings', 0, 1, 0, 0, 'all'),
        p('farmers', 0, 1, 0, 0, 'all'),
        p('notifications', 0, 1, 0, 0, 'all'),
      ],
    },
  },
  '9826000003': {
    password: 'password',
    me: {
      user: {
        id: 3,
        name: 'Pooja Verma',
        name_hi: 'पूजा वर्मा',
        phone: '9826000003',
        village: 'Hatod',
        preferred_lang: 'en',
        is_active: true,
      },
      role: { id: 3, name: 'staff' },
      permissions: [
        p('callbacks', 1, 1, 1, 0, 'all'),
        p('bookings', 1, 1, 1, 1, 'all'),
        p('farmers', 1, 1, 1, 0, 'all'),
        p('fields', 1, 1, 1, 0, 'all'),
        p('machines', 0, 1, 1, 0, 'all'),
        p('repairs', 1, 1, 1, 0, 'all'),
        p('tools', 1, 1, 1, 0, 'all'),
        p('bills', 0, 1, 1, 0, 'all'),
        p('payments', 1, 1, 0, 0, 'all'),
        p('notifications', 1, 1, 1, 0, 'all'),
        p('logs', 0, 1, 0, 0, 'all'),
      ],
    },
  },
  '9826000004': {
    password: 'password',
    me: {
      user: {
        id: 4,
        name: 'Rameshwar Patidar',
        name_hi: 'रामेश्वर पाटीदार',
        phone: '9826000004',
        village: 'Gautampura',
        preferred_lang: 'hi',
        is_active: true,
      },
      role: { id: 4, name: 'operator' },
      permissions: [
        p('jobs', 0, 1, 1, 0, 'own'),
        p('diesel', 1, 1, 0, 0, 'own'),
        p('repairs', 1, 1, 0, 0, 'own'),
        p('notifications', 0, 1, 1, 0, 'own'),
      ],
    },
  },
  '9826011001': {
    password: 'password',
    me: {
      user: {
        id: 101,
        name: 'Devendra Patidar',
        name_hi: 'देवेंद्र पाटीदार',
        phone: '9826011001',
        village: 'Depalpur',
        preferred_lang: 'hi',
        is_active: true,
      },
      role: { id: 5, name: 'farmer' },
      permissions: [
        p('bookings', 1, 1, 1, 1, 'own'),
        p('fields', 1, 1, 1, 0, 'own'),
        p('notifications', 0, 1, 1, 0, 'own'),
        p('bills', 0, 1, 0, 0, 'own'),
      ],
    },
  },
  '9826011002': {
    password: 'password',
    me: {
      user: {
        id: 102,
        name: 'Sunita Bai',
        name_hi: 'सुनीता बाई',
        phone: '9826011002',
        village: 'Sanwer',
        preferred_lang: 'hi',
        is_active: true,
      },
      role: { id: 5, name: 'farmer' },
      permissions: [
        p('bookings', 1, 1, 1, 1, 'own'),
        p('fields', 1, 1, 1, 0, 'own'),
        p('notifications', 0, 1, 1, 0, 'own'),
        p('bills', 0, 1, 0, 0, 'own'),
      ],
    },
  },
};

// Lightweight mock bookings preview so Phase 1 shared components (DataTable, StatusBadge, ActionGuard) are testable immediately.
const MOCK_BOOKINGS_PREVIEW = [
  {
    id: 1,
    farmer_id: 101,
    farmer_name: 'Devendra Patidar',
    village: 'Depalpur',
    machine_code: 'TR-01 + SD-02',
    crop: 'Wheat',
    start_at: '2026-12-20T03:30:00Z',
    queue_no: 1,
    job_code: '4821',
    status: 'booked',
  },
  {
    id: 2,
    farmer_id: 102,
    farmer_name: 'Sunita Bai',
    village: 'Sanwer',
    machine_code: 'CH-01',
    crop: 'Soybean',
    start_at: '2026-12-20T05:00:00Z',
    queue_no: 2,
    job_code: '7319',
    status: 'in_progress',
  },
  {
    id: 3,
    farmer_id: 101,
    farmer_name: 'Devendra Patidar',
    village: 'Depalpur',
    machine_code: 'TR-04',
    crop: 'Potato',
    start_at: '2026-12-18T04:00:00Z',
    queue_no: 1,
    job_code: '1904',
    status: 'done',
  },
];

function delay(ms = 160) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function normalizePhone(raw) {
  const digits = String(raw || '').replace(/\D/g, '');
  return digits.length > 10 ? digits.slice(-10) : digits;
}

function makeToken(phone) {
  return `mock-jwt.${phone}`;
}

function parsePhoneFromToken(token) {
  if (!token || !token.startsWith('mock-jwt.')) return null;
  const phone = token.slice('mock-jwt.'.length);
  return MOCK_USERS[phone] ? phone : null;
}

function mockError(status, message, extra = {}) {
  return { __mockError: true, status, body: { detail: message, message, ...extra } };
}

/** Returns seeded user accounts across all 5 v4 roles (including 2 farmers) for the dev login picker. */
export function getDevPickerUsers() {
  return Object.values(MOCK_USERS).map(({ me }) => ({
    id: me.user.id,
    name: me.user.name,
    name_hi: me.user.name_hi,
    phone: me.user.phone,
    village: me.user.village,
    role: me.role.name,
    preferred_lang: me.user.preferred_lang,
  }));
}

/**
 * Dispatches a mock API request returning v4-shaped JSON responses or structured HTTP errors.
 * @param {string} path
 * @param {{ method?: string, body?: any, token?: string | null }} options
 */
export async function mockDispatch(path, { method = 'GET', body = null, token = null } = {}) {
  await delay(140);
  const upperMethod = method.toUpperCase();

  if (path === API_PATHS.auth.devUsers && upperMethod === 'GET') {
    return getDevPickerUsers();
  }

  if (path === API_PATHS.auth.login && upperMethod === 'POST') {
    const phone = normalizePhone(body?.phone);
    const password = String(body?.password || '');
    const record = MOCK_USERS[phone];
    if (!record || record.password !== password) {
      return mockError(401, 'Invalid phone number or password. Use "password" in mock mode.');
    }
    return {
      access_token: makeToken(phone),
      token_type: 'bearer',
      user: record.me.user,
      role: record.me.role,
    };
  }

  if (path === API_PATHS.auth.logout && upperMethod === 'POST') {
    return { ok: true };
  }

  // Authenticated routes
  const authedPhone = parsePhoneFromToken(token);
  if (!authedPhone) {
    return mockError(401, 'Session expired. Please sign in again.');
  }

  const currentMe = MOCK_USERS[authedPhone].me;

  if (path === API_PATHS.me && upperMethod === 'GET') {
    return currentMe;
  }

  // Scoped bookings preview for Phase 1 shared component verification
  if (path === API_PATHS.bookings && upperMethod === 'GET') {
    const perm = currentMe.permissions.find((item) => item.module === 'bookings');
    if (!perm || !perm.can_read) {
      return mockError(403, 'You do not have permission to view bookings.');
    }
    if (perm.scope === 'own') {
      return MOCK_BOOKINGS_PREVIEW.filter((b) => b.farmer_id === currentMe.user.id);
    }
    return MOCK_BOOKINGS_PREVIEW;
  }

  // Debug error triggers for Phase 1 error-handling verification
  if (path.startsWith('/api/debug/error/')) {
    const code = Number(path.split('/').pop());
    if (code === 403) return mockError(403, 'Permission denied for this module action.');
    if (code === 404) return mockError(404, 'Record not found or outside your access scope.');
    if (code === 409) {
      return mockError(409, 'Slot already taken for Tractor TR-01 + Seed Drill SD-02.', {
        suggested_slot: {
          start_at: '2026-12-20T06:00:00Z',
          end_at: '2026-12-20T08:00:00Z',
          machine_code: 'TR-01 + SD-02',
        },
      });
    }
    return mockError(401, 'Authentication required.');
  }

  return mockError(404, `Mock endpoint ${upperMethod} ${path} will be added in its upcoming phase.`);
}
