// Stateful mock API router & v4 fixtures used strictly when VITE_USE_MOCK=true.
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
        p('fields', 1, 1, 1, 1, 'own'),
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
        p('fields', 1, 1, 1, 1, 'own'),
        p('notifications', 0, 1, 1, 0, 'own'),
        p('bills', 0, 1, 0, 0, 'own'),
      ],
    },
  },
};

const VILLAGES = [
  { id: 1, name: 'Depalpur', name_hi: 'देपालपुर', district: 'Indore', bigha_to_acre: 0.625 },
  { id: 2, name: 'Sanwer', name_hi: 'सांवेर', district: 'Indore', bigha_to_acre: 0.625 },
  { id: 3, name: 'Mhow', name_hi: 'महू', district: 'Indore', bigha_to_acre: 0.6 },
  { id: 4, name: 'Betma', name_hi: 'बेटमा', district: 'Indore', bigha_to_acre: 0.625 },
  { id: 5, name: 'Hatod', name_hi: 'हातोद', district: 'Indore', bigha_to_acre: 0.625 },
  { id: 6, name: 'Gautampura', name_hi: 'गौतमपुरा', district: 'Indore', bigha_to_acre: 0.61 },
];

const MACHINE_TYPES = [
  { id: 1, code: 'rotavator', name: 'Tractor + Rotavator', name_hi: 'ट्रैक्टर + रोटावेटर', unit: 'hour', rate: 1000, needs_tractor: false },
  { id: 2, code: 'seed_drill', name: 'Seed Drill', name_hi: 'सीड ड्रिल', unit: 'acre', rate: 900, needs_tractor: true },
  { id: 3, code: 'harvester', name: 'Combine Harvester', name_hi: 'कम्बाइन हार्वेस्टर', unit: 'acre', rate: 2000, needs_tractor: false },
  { id: 4, code: 'straw_reaper', name: 'Straw Reaper', name_hi: 'स्ट्रॉ रीपर', unit: 'acre', rate: 800, needs_tractor: true },
];

let nextFieldId = 10;
let FIELDS = [
  { id: 1, farmer_id: 101, village_id: 1, village_name: 'Depalpur', village_name_hi: 'देपालपुर', name: 'North Well Plot', acres: 3.5, updated_at: '2026-12-10T06:00:00Z' },
  { id: 2, farmer_id: 101, village_id: 1, village_name: 'Depalpur', village_name_hi: 'देपालपुर', name: 'Canal Road Field', acres: 2.0, updated_at: '2026-12-12T08:30:00Z' },
  { id: 3, farmer_id: 102, village_id: 2, village_name: 'Sanwer', village_name_hi: 'सांवेर', name: 'Temple Side Khet', acres: 4.2, updated_at: '2026-12-11T05:15:00Z' },
];

let nextBookingId = 10;
let BOOKINGS = [
  {
    id: 1,
    farmer_id: 101,
    farmer_name: 'Devendra Patidar',
    farmer_phone: '9826011001',
    field_id: 1,
    field_name: 'North Well Plot',
    acres: 3.5,
    village_name: 'Depalpur',
    village_name_hi: 'देपालपुर',
    machine_type_id: 2,
    machine_type_name: 'Seed Drill',
    machine_type_name_hi: 'सीड ड्रिल',
    machine_code: 'SD-02',
    tractor_code: 'TR-01',
    operator_name: 'Rameshwar Patidar',
    operator_name_hi: 'रामेश्वर पाटीदार',
    crop: 'Wheat',
    start_at: '2026-12-20T03:30:00Z',
    end_at: '2026-12-20T05:30:00Z',
    rate: 900,
    unit: 'acre',
    queue_no: 1,
    job_code: '4821',
    status: 'booked',
    delay_flag: null,
    created_at: '2026-12-19T05:10:00Z',
  },
  {
    id: 2,
    farmer_id: 102,
    farmer_name: 'Sunita Bai',
    farmer_phone: '9826011002',
    field_id: 3,
    field_name: 'Temple Side Khet',
    acres: 4.2,
    village_name: 'Sanwer',
    village_name_hi: 'सांवेर',
    machine_type_id: 3,
    machine_type_name: 'Combine Harvester',
    machine_type_name_hi: 'कम्बाइन हार्वेस्टर',
    machine_code: 'CH-01',
    tractor_code: null,
    operator_name: 'Vikram Solanki',
    operator_name_hi: 'विक्रम सोलंकी',
    crop: 'Soybean',
    start_at: '2026-12-20T05:00:00Z',
    end_at: '2026-12-20T08:00:00Z',
    rate: 2000,
    unit: 'acre',
    queue_no: 2,
    job_code: '7319',
    status: 'in_progress',
    delay_flag: null,
    created_at: '2026-12-19T04:20:00Z',
  },
  {
    id: 3,
    farmer_id: 101,
    farmer_name: 'Devendra Patidar',
    farmer_phone: '9826011001',
    field_id: 2,
    field_name: 'Canal Road Field',
    acres: 2.0,
    village_name: 'Depalpur',
    village_name_hi: 'देपालपुर',
    machine_type_id: 1,
    machine_type_name: 'Tractor + Rotavator',
    machine_type_name_hi: 'ट्रैक्टर + रोटावेटर',
    machine_code: 'TR-04',
    tractor_code: null,
    operator_name: 'Rameshwar Patidar',
    operator_name_hi: 'रामेश्वर पाटीदार',
    crop: 'Potato',
    start_at: '2026-12-17T04:00:00Z',
    end_at: '2026-12-17T08:36:00Z',
    rate: 1000,
    unit: 'hour',
    queue_no: 1,
    job_code: '1904',
    status: 'done',
    delay_flag: null,
    created_at: '2026-12-16T06:00:00Z',
  },
  {
    id: 4,
    farmer_id: 101,
    farmer_name: 'Devendra Patidar',
    farmer_phone: '9826011001',
    field_id: 1,
    field_name: 'North Well Plot',
    acres: 3.5,
    village_name: 'Depalpur',
    village_name_hi: 'देपालपुर',
    machine_type_id: 3,
    machine_type_name: 'Combine Harvester',
    machine_type_name_hi: 'कम्बाइन हार्वेस्टर',
    machine_code: 'CH-02',
    tractor_code: null,
    operator_name: 'Harish Meena',
    operator_name_hi: 'हरीश मीना',
    crop: 'Wheat',
    start_at: '2026-12-21T04:00:00Z',
    end_at: '2026-12-21T07:00:00Z',
    rate: 2000,
    unit: 'acre',
    queue_no: 3,
    job_code: '5502',
    status: 'booked',
    delay_flag: 'rain',
    created_at: '2026-12-19T07:00:00Z',
  },
];

let NOTIFICATIONS = [
  {
    id: 1,
    user_id: 101,
    booking_id: 4,
    type: 'rain',
    text_hi: 'देपालपुर में 21 दिसंबर को बारिश की संभावना है। अपनी बुकिंग #4 (कम्बाइन हार्वेस्टर) पर विकल्प चुनें: रखें / समय बदलें / रद्द करें।',
    text_en: 'Rain is expected in Depalpur on 21 Dec. Please choose an action for booking #4 (Combine Harvester): Keep / Reschedule / Cancel.',
    response: null,
    is_read: false,
    created_at: '2026-12-19T09:10:00Z',
  },
  {
    id: 2,
    user_id: 101,
    booking_id: 1,
    type: 'confirm',
    text_hi: 'आपकी सीड ड्रिल (SD-02 + TR-01) बुकिंग पक्की हो गई है। कतार नंबर: 1, जॉब कोड: 4821।',
    text_en: 'Your Seed Drill (SD-02 + TR-01) booking is confirmed. Queue #1, Job Code: 4821.',
    response: null,
    is_read: false,
    created_at: '2026-12-19T05:12:00Z',
  },
  {
    id: 3,
    user_id: 101,
    booking_id: 3,
    type: 'straw_reaper',
    text_hi: 'कटाई पूरी हो गई है। पराली न जलाएँ (जुर्माने से बचें) — अभी ₹800/एकड़ में स्ट्रॉ रीपर बुक करें।',
    text_en: 'Harvest is complete. Avoid stubble-burning penalties — book a Straw Reaper now at ₹800/acre.',
    response: null,
    is_read: true,
    created_at: '2026-12-18T11:30:00Z',
  },
  {
    id: 4,
    user_id: 101,
    booking_id: null,
    type: 'reminder',
    text_hi: 'आपके खाते में ₹2,600 बकाया हैं। कृपया नकद या UPI से भुगतान करें।',
    text_en: 'You have ₹2,600 pending in your khata balance. Please pay via Cash or UPI.',
    response: null,
    is_read: true,
    created_at: '2026-12-18T08:00:00Z',
  },
  {
    id: 5,
    user_id: 102,
    booking_id: 2,
    type: 'repair',
    text_hi: 'कम्बाइन हार्वेस्टर CH-01 में हल्की मरम्मत चल रही है। अपनी बुकिंग #2 के लिए रखें / समय बदलें / रद्द करें चुनें।',
    text_en: 'Combine Harvester CH-01 needs minor repair. Please choose Keep / Reschedule / Cancel for booking #2.',
    response: null,
    is_read: false,
    created_at: '2026-12-19T08:45:00Z',
  },
];

// Bill amounts match the exact examples in the project specification (GST always ₹0).
const BILLS = [
  {
    id: 1,
    farmer_id: 101,
    booking_id: 3,
    description: 'Tractor + Rotavator (TR-04) — Canal Road Field',
    description_hi: 'ट्रैक्टर + रोटावेटर (TR-04) — नहर रोड खेत',
    meter_start: 120.0,
    meter_end: 124.6,
    stuck_hours: 1.0,
    qty: 3.6,
    unit: 'hour',
    rate: 1000,
    discount: 0,
    gst_amount: 0,
    amount: 3600,
    paid_amount: 2000,
    due_amount: 1600,
    status: 'partly_paid',
    created_at: '2026-12-17T08:40:00Z',
  },
  {
    id: 2,
    farmer_id: 101,
    booking_id: null,
    description: 'Sprayer (SP-05) — 2 days, 3 days late, ₹500 damage (₹1,000 deposit kept)',
    description_hi: 'स्प्रेयर (SP-05) — 2 दिन किराया, 3 दिन लेट, ₹500 नुकसान (₹1,000 जमा कटा)',
    meter_start: null,
    meter_end: null,
    stuck_hours: 0,
    qty: 2,
    unit: 'day',
    rate: 300,
    discount: 0,
    late_fee: 900,
    damage_fee: 500,
    deposit_adjusted: 1000,
    gst_amount: 0,
    amount: 1000,
    paid_amount: 0,
    due_amount: 1000,
    status: 'unpaid',
    created_at: '2026-12-15T12:00:00Z',
  },
  {
    id: 3,
    farmer_id: 101,
    booking_id: null,
    description: 'Seed Drill (SD-01) — North Well Plot (3 acres)',
    description_hi: 'सीड ड्रिल (SD-01) — उत्तर कुआँ खेत (3 एकड़)',
    meter_start: null,
    meter_end: null,
    stuck_hours: 0,
    qty: 3,
    unit: 'acre',
    rate: 900,
    discount: 0,
    gst_amount: 0,
    amount: 2700,
    paid_amount: 2700,
    due_amount: 0,
    status: 'paid',
    created_at: '2026-12-08T09:15:00Z',
  },
  {
    id: 4,
    farmer_id: 102,
    booking_id: null,
    description: 'Combine Harvester (CH-01) — 3 acres (10% group discount)',
    description_hi: 'कम्बाइन हार्वेस्टर (CH-01) — 3 एकड़ (10% समूह छूट)',
    meter_start: null,
    meter_end: null,
    stuck_hours: 0,
    qty: 3,
    unit: 'acre',
    rate: 2000,
    discount: 600,
    gst_amount: 0,
    amount: 5400,
    paid_amount: 0,
    due_amount: 5400,
    status: 'unpaid',
    created_at: '2026-12-16T10:20:00Z',
  },
];

function delay(ms = 140) {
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

function getPerm(me, moduleName) {
  return me.permissions.find((item) => item.module === moduleName) || null;
}

function buildSlots(dateStr, machineTypeId) {
  const mt = MACHINE_TYPES.find((m) => m.id === Number(machineTypeId)) || MACHINE_TYPES[0];
  const baseDate = dateStr || '2026-12-20';
  const machineCode =
    mt.id === 1 ? 'TR-03' : mt.id === 2 ? 'SD-02' : mt.id === 3 ? 'CH-02' : 'SR-01';
  const tractorCode = mt.needs_tractor ? 'TR-05' : null;
  return [
    {
      slot_id: `${baseDate}-${mt.id}-07`,
      start_at: `${baseDate}T01:30:00Z`,
      end_at: `${baseDate}T03:30:00Z`,
      machine_code: machineCode,
      tractor_code: tractorCode,
      operator_name: 'Rameshwar Patidar',
      operator_name_hi: 'रामेश्वर पाटीदार',
      travel_gap_min: 0,
      available: true,
    },
    {
      slot_id: `${baseDate}-${mt.id}-10`,
      start_at: `${baseDate}T04:30:00Z`,
      end_at: `${baseDate}T06:30:00Z`,
      machine_code: machineCode,
      tractor_code: tractorCode,
      operator_name: 'Santosh Parmar',
      operator_name_hi: 'संतोष परमार',
      travel_gap_min: 30,
      available: true,
      simulate_conflict: true, // Demonstrates live 409 conflict + next free slot flow in mock mode
    },
    {
      slot_id: `${baseDate}-${mt.id}-13`,
      start_at: `${baseDate}T07:30:00Z`,
      end_at: `${baseDate}T09:30:00Z`,
      machine_code: machineCode,
      tractor_code: tractorCode,
      operator_name: 'Harish Meena',
      operator_name_hi: 'हरीश मीना',
      travel_gap_min: 30,
      available: true,
    },
  ];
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
 * @param {{ method?: string, body?: any, params?: any, token?: string | null }} options
 */
export async function mockDispatch(path, { method = 'GET', body = null, params = {}, token = null } = {}) {
  await delay(130);
  const upper = method.toUpperCase();

  if (path === API_PATHS.auth.devUsers && upper === 'GET') {
    return getDevPickerUsers();
  }

  if (path === API_PATHS.auth.login && upper === 'POST') {
    const phone = normalizePhone(body?.phone);
    const password = String(body?.password || '');
    const record = MOCK_USERS[phone];
    if (!record || record.password !== password) {
      return mockError(401, 'Invalid phone number or password. Use "password" in mock mode.');
    }
    return { access_token: makeToken(phone), token_type: 'bearer', user: record.me.user, role: record.me.role };
  }

  if (path === API_PATHS.auth.logout && upper === 'POST') {
    return { ok: true };
  }

  const authedPhone = parsePhoneFromToken(token);
  if (!authedPhone) return mockError(401, 'Session expired. Please sign in again.');
  const me = MOCK_USERS[authedPhone].me;

  if (path === API_PATHS.me && upper === 'GET') return me;

  // Lookup reference data (readable by signed-in users for forms)
  if (path === API_PATHS.villages && upper === 'GET') return VILLAGES;
  if (path === API_PATHS.machineTypes && upper === 'GET') return MACHINE_TYPES;

  // FIELDS (backend converts bigha -> acres)
  if (path === API_PATHS.fields) {
    const perm = getPerm(me, 'fields');
    if (upper === 'GET') {
      if (!perm?.can_read) return mockError(403, 'Not allowed to view fields.');
      return perm.scope === 'own' ? FIELDS.filter((f) => f.farmer_id === me.user.id) : FIELDS;
    }
    if (upper === 'POST') {
      if (!perm?.can_create) return mockError(403, 'Not allowed to add fields.');
      const village = VILLAGES.find((v) => v.id === Number(body?.village_id)) || VILLAGES[0];
      const rawVal = Number(body?.input_value || 0);
      const unit = body?.input_unit === 'bigha' ? 'bigha' : 'acre';
      const acres = unit === 'bigha' ? Number((rawVal * village.bigha_to_acre).toFixed(2)) : Number(rawVal.toFixed(2));
      const row = {
        id: nextFieldId++,
        farmer_id: me.user.id,
        village_id: village.id,
        village_name: village.name,
        village_name_hi: village.name_hi,
        name: String(body?.name || '').trim(),
        acres,
        updated_at: new Date().toISOString(),
      };
      FIELDS = [row, ...FIELDS];
      return row;
    }
  }

  const fieldIdMatch = path.match(/^\/api\/fields\/(\d+)$/);
  if (fieldIdMatch) {
    const id = Number(fieldIdMatch[1]);
    const perm = getPerm(me, 'fields');
    const idx = FIELDS.findIndex((f) => f.id === id);
    if (idx === -1) return mockError(404, 'Field not found.');
    if (perm?.scope === 'own' && FIELDS[idx].farmer_id !== me.user.id) return mockError(404, 'Field not found.');
    if (upper === 'PATCH') {
      if (!perm?.can_update) return mockError(403, 'Not allowed to edit fields.');
      const village = VILLAGES.find((v) => v.id === Number(body?.village_id ?? FIELDS[idx].village_id)) || VILLAGES[0];
      const rawVal = Number(body?.input_value ?? FIELDS[idx].acres);
      const unit = body?.input_unit === 'bigha' ? 'bigha' : 'acre';
      const acres = unit === 'bigha' ? Number((rawVal * village.bigha_to_acre).toFixed(2)) : Number(rawVal.toFixed(2));
      FIELDS[idx] = {
        ...FIELDS[idx],
        name: body?.name ? String(body.name).trim() : FIELDS[idx].name,
        village_id: village.id,
        village_name: village.name,
        village_name_hi: village.name_hi,
        acres,
        updated_at: new Date().toISOString(),
      };
      return FIELDS[idx];
    }
    if (upper === 'DELETE') {
      if (!perm?.can_delete) return mockError(403, 'Not allowed to delete fields.');
      FIELDS = FIELDS.filter((f) => f.id !== id);
      return { ok: true };
    }
  }

  // SLOTS
  if (path === API_PATHS.slots && upper === 'GET') {
    const perm = getPerm(me, 'bookings');
    if (!perm?.can_read) return mockError(403, 'Not allowed to view slots.');
    return buildSlots(params?.date, params?.machine_type_id);
  }

  // BOOKINGS
  if (path === API_PATHS.bookings) {
    const perm = getPerm(me, 'bookings');
    if (upper === 'GET') {
      if (!perm?.can_read) return mockError(403, 'Not allowed to view bookings.');
      const rows = perm.scope === 'own' ? BOOKINGS.filter((b) => b.farmer_id === me.user.id) : BOOKINGS;
      return [...rows].sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
    }
    if (upper === 'POST') {
      if (!perm?.can_create) return mockError(403, 'Not allowed to create bookings.');
      if (body?.simulate_conflict) {
        const nextDate = (body?.start_at || '2026-12-20T04:30:00Z').slice(0, 10);
        return mockError(409, 'This slot was just booked by another farmer. Please pick the next free slot.', {
          suggested_slot: {
            slot_id: `${nextDate}-${body.machine_type_id}-13`,
            start_at: `${nextDate}T07:30:00Z`,
            end_at: `${nextDate}T09:30:00Z`,
            machine_code: body?.machine_code || 'TR-03',
            tractor_code: body?.tractor_code || null,
            operator_name: 'Harish Meena',
            operator_name_hi: 'हरीश मीना',
          },
        });
      }
      const mt = MACHINE_TYPES.find((m) => m.id === Number(body?.machine_type_id)) || MACHINE_TYPES[0];
      const field = FIELDS.find((f) => f.id === Number(body?.field_id)) || FIELDS[0];
      const queueNo = BOOKINGS.filter((b) => b.status === 'booked').length + 1;
      const jobCode = String(1000 + Math.floor(Math.random() * 9000));
      const newBooking = {
        id: nextBookingId++,
        farmer_id: me.user.id,
        farmer_name: me.user.name,
        farmer_phone: me.user.phone,
        field_id: field.id,
        field_name: field.name,
        acres: field.acres,
        village_name: field.village_name,
        village_name_hi: field.village_name_hi,
        machine_type_id: mt.id,
        machine_type_name: mt.name,
        machine_type_name_hi: mt.name_hi,
        machine_code: body?.machine_code || 'TR-03',
        tractor_code: body?.tractor_code || (mt.needs_tractor ? 'TR-05' : null),
        operator_name: body?.operator_name || 'Rameshwar Patidar',
        operator_name_hi: body?.operator_name_hi || 'रामेश्वर पाटीदार',
        crop: body?.crop || 'Wheat',
        start_at: body?.start_at,
        end_at: body?.end_at,
        rate: mt.rate,
        unit: mt.unit,
        queue_no: queueNo,
        job_code: jobCode,
        status: 'booked',
        delay_flag: null,
        created_at: new Date().toISOString(),
      };
      BOOKINGS = [newBooking, ...BOOKINGS];
      NOTIFICATIONS = [
        {
          id: Date.now(),
          user_id: me.user.id,
          booking_id: newBooking.id,
          type: 'confirm',
          text_hi: `आपकी ${mt.name_hi} (${newBooking.machine_code}) बुकिंग पक्की है। कतार नंबर: ${queueNo}, जॉब कोड: ${jobCode}।`,
          text_en: `Your ${mt.name} (${newBooking.machine_code}) booking is confirmed. Queue #${queueNo}, Job Code: ${jobCode}.`,
          response: null,
          is_read: false,
          created_at: new Date().toISOString(),
        },
        ...NOTIFICATIONS,
      ];
      return newBooking;
    }
  }

  const bookingMatch = path.match(/^\/api\/bookings\/(\d+)(\/(reschedule|cancel))?$/);
  if (bookingMatch) {
    const id = Number(bookingMatch[1]);
    const action = bookingMatch[3];
    const perm = getPerm(me, 'bookings');
    const idx = BOOKINGS.findIndex((b) => b.id === id);
    if (idx === -1) return mockError(404, 'Booking not found.');
    if (perm?.scope === 'own' && BOOKINGS[idx].farmer_id !== me.user.id) {
      return mockError(404, 'Booking not found or outside your access scope.');
    }
    if (!action && upper === 'GET') {
      if (!perm?.can_read) return mockError(403, 'Not allowed to view bookings.');
      return BOOKINGS[idx];
    }
    if (action === 'reschedule' && upper === 'POST') {
      if (!perm?.can_update) return mockError(403, 'Not allowed to reschedule bookings.');
      if (body?.simulate_conflict) {
        const nextDate = (body?.start_at || '2026-12-21T04:30:00Z').slice(0, 10);
        return mockError(409, 'Selected reschedule slot is already taken.', {
          suggested_slot: {
            slot_id: `${nextDate}-${BOOKINGS[idx].machine_type_id}-13`,
            start_at: `${nextDate}T07:30:00Z`,
            end_at: `${nextDate}T09:30:00Z`,
            machine_code: BOOKINGS[idx].machine_code,
            operator_name: 'Harish Meena',
            operator_name_hi: 'हरीश मीना',
          },
        });
      }
      BOOKINGS[idx] = {
        ...BOOKINGS[idx],
        start_at: body?.start_at || BOOKINGS[idx].start_at,
        end_at: body?.end_at || BOOKINGS[idx].end_at,
        status: 'booked',
        delay_flag: null,
      };
      return BOOKINGS[idx];
    }
    if (action === 'cancel' && upper === 'POST') {
      if (!perm?.can_delete && !perm?.can_update) return mockError(403, 'Not allowed to cancel bookings.');
      BOOKINGS[idx] = { ...BOOKINGS[idx], status: 'cancelled' };
      return BOOKINGS[idx];
    }
  }

  // NOTIFICATIONS
  if (path === API_PATHS.notifications && upper === 'GET') {
    const perm = getPerm(me, 'notifications');
    if (!perm?.can_read) return mockError(403, 'Not allowed to view notifications.');
    const rows = perm.scope === 'own' ? NOTIFICATIONS.filter((n) => n.user_id === me.user.id) : NOTIFICATIONS;
    return [...rows].sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
  }

  const notifMatch = path.match(/^\/api\/notifications\/(\d+)\/(read|respond)$/);
  if (notifMatch && upper === 'POST') {
    const id = Number(notifMatch[1]);
    const action = notifMatch[2];
    const perm = getPerm(me, 'notifications');
    const idx = NOTIFICATIONS.findIndex((n) => n.id === id);
    if (idx === -1) return mockError(404, 'Notification not found.');
    if (perm?.scope === 'own' && NOTIFICATIONS[idx].user_id !== me.user.id) {
      return mockError(404, 'Notification not found.');
    }
    if (action === 'read') {
      NOTIFICATIONS[idx] = { ...NOTIFICATIONS[idx], is_read: true };
      return NOTIFICATIONS[idx];
    }
    if (action === 'respond') {
      if (!perm?.can_update) return mockError(403, 'Not allowed to respond to notifications.');
      const reply = body?.response;
      NOTIFICATIONS[idx] = { ...NOTIFICATIONS[idx], response: reply, is_read: true };
      if (reply === 'cancel' && NOTIFICATIONS[idx].booking_id) {
        const bIdx = BOOKINGS.findIndex((b) => b.id === NOTIFICATIONS[idx].booking_id);
        if (bIdx !== -1) BOOKINGS[bIdx] = { ...BOOKINGS[bIdx], status: 'cancelled' };
      }
      return NOTIFICATIONS[idx];
    }
  }

  // BILLS (summary computed by backend, never by UI)
  if (path === API_PATHS.bills && upper === 'GET') {
    const perm = getPerm(me, 'bills');
    if (!perm?.can_read) return mockError(403, 'Not allowed to view bills.');
    const items = perm.scope === 'own' ? BILLS.filter((b) => b.farmer_id === me.user.id) : BILLS;
    const total_due = items.reduce((s, b) => s + b.due_amount, 0);
    const total_paid = items.reduce((s, b) => s + b.paid_amount, 0);
    return { summary: { total_due, total_paid, count: items.length }, items };
  }

  // Debug error triggers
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

  return mockError(404, `Mock endpoint ${upper} ${path} will be added in its upcoming phase.`);
}
