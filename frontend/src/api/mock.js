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

// --- Phase 3 Staff Mock Fixtures ---
let nextFarmerId = 110;
let FARMERS = [
  { id: 101, name: 'Devendra Patidar', name_hi: 'देवेंद्र पाटीदार', phone: '9826011001', village_id: 1, village_name: 'Depalpur', village_name_hi: 'देपालपुर', group_discount_pct: 0, is_active: true },
  { id: 102, name: 'Sunita Bai', name_hi: 'सुनीता बाई', phone: '9826011002', village_id: 2, village_name: 'Sanwer', village_name_hi: 'सांवेर', group_discount_pct: 10, is_active: true },
  { id: 103, name: 'Mahesh Yadav', name_hi: 'महेश यादव', phone: '9826011003', village_id: 4, village_name: 'Betma', village_name_hi: 'बेटमा', group_discount_pct: 0, is_active: true },
  { id: 104, name: 'Kailash Sharma', name_hi: 'कैलाश शर्मा', phone: '9826011004', village_id: 3, village_name: 'Mhow', village_name_hi: 'महू', group_discount_pct: 10, is_active: true },
];

let nextCallbackId = 10;
let CALLBACKS = [
  { id: 1, phone: '9826011003', farmer_id: 103, farmer_name: 'Mahesh Yadav', note: 'Asked about seed drill slot tomorrow morning', tries: 1, status: 'open', created_at: '2026-12-19T06:15:00Z' },
  { id: 2, phone: '9826099112', farmer_id: null, farmer_name: null, note: 'New caller from Hatod — needs rotavator', tries: 2, status: 'open', created_at: '2026-12-19T07:40:00Z' },
  { id: 3, phone: '9826011001', farmer_id: 101, farmer_name: 'Devendra Patidar', note: 'Confirmed arrival time for SD-02', tries: 1, status: 'closed', created_at: '2026-12-19T04:00:00Z' },
];

let MACHINES = [
  { id: 1, code: 'TR-01', type_id: 1, type_name: 'Tractor + Rotavator', type_name_hi: 'ट्रैक्टर + रोटावेटर', status: 'busy', engine_hours: 412, service_due_at_hours: 420, service_warning: true, is_tool: false },
  { id: 2, code: 'TR-02', type_id: 1, type_name: 'Tractor + Rotavator', type_name_hi: 'ट्रैक्टर + रोटावेटर', status: 'available', engine_hours: 290, service_due_at_hours: 400, service_warning: false, is_tool: false },
  { id: 3, code: 'TR-03', type_id: 1, type_name: 'Tractor + Rotavator', type_name_hi: 'ट्रैक्टर + रोटावेटर', status: 'available', engine_hours: 350, service_due_at_hours: 400, service_warning: false, is_tool: false },
  { id: 4, code: 'TR-04', type_id: 1, type_name: 'Tractor + Rotavator', type_name_hi: 'ट्रैक्टर + रोटावेटर', status: 'available', engine_hours: 498, service_due_at_hours: 500, service_warning: true, is_tool: false },
  { id: 5, code: 'TR-05', type_id: 1, type_name: 'Tractor + Rotavator', type_name_hi: 'ट्रैक्टर + रोटावेटर', status: 'available', engine_hours: 185, service_due_at_hours: 300, service_warning: false, is_tool: false },
  { id: 6, code: 'SD-01', type_id: 2, type_name: 'Seed Drill', type_name_hi: 'सीड ड्रिल', status: 'available', engine_hours: 120, service_due_at_hours: 250, service_warning: false, is_tool: false },
  { id: 7, code: 'SD-02', type_id: 2, type_name: 'Seed Drill', type_name_hi: 'सीड ड्रिल', status: 'busy', engine_hours: 145, service_due_at_hours: 250, service_warning: false, is_tool: false },
  { id: 8, code: 'CH-01', type_id: 3, type_name: 'Combine Harvester', type_name_hi: 'कम्बाइन हार्वेस्टर', status: 'in_repair', engine_hours: 615, service_due_at_hours: 620, service_warning: true, is_tool: false },
  { id: 9, code: 'CH-02', type_id: 3, type_name: 'Combine Harvester', type_name_hi: 'कम्बाइन हार्वेस्टर', status: 'available', engine_hours: 380, service_due_at_hours: 500, service_warning: false, is_tool: false },
  { id: 10, code: 'SR-01', type_id: 4, type_name: 'Straw Reaper', type_name_hi: 'स्ट्रॉ रीपर', status: 'available', engine_hours: 92, service_due_at_hours: 200, service_warning: false, is_tool: false },
  { id: 11, code: 'SP-05', type_id: 5, type_name: 'Power Sprayer', type_name_hi: 'पावर स्प्रेयर', status: 'busy', engine_hours: 0, service_due_at_hours: 0, service_warning: false, is_tool: true },
  { id: 12, code: 'PM-02', type_id: 5, type_name: 'Water Pump', type_name_hi: 'वॉटर पंप', status: 'available', engine_hours: 0, service_due_at_hours: 0, service_warning: false, is_tool: true },
];

let OPERATORS = [
  { id: 4, name: 'Rameshwar Patidar', name_hi: 'रामेश्वर पाटीदार', phone: '9826000004', village_name: 'Gautampura', hourly_wage: 120, on_leave: false },
  { id: 6, name: 'Vikram Solanki', name_hi: 'विक्रम सोलंकी', phone: '9826000006', village_name: 'Sanwer', hourly_wage: 130, on_leave: false },
  { id: 7, name: 'Harish Meena', name_hi: 'हरीश मीना', phone: '9826000007', village_name: 'Depalpur', hourly_wage: 115, on_leave: true },
  { id: 8, name: 'Santosh Parmar', name_hi: 'संतोष परमार', phone: '9826000008', village_name: 'Betma', hourly_wage: 120, on_leave: false },
];

let nextRepairId = 10;
let REPAIRS = [
  { id: 1, machine_id: 8, machine_code: 'CH-01', type: 'breakdown', issue: 'Thresher belt cracked mid-harvest', cost: 4200, status: 'open', reported_by: 'Vikram Solanki', created_at: '2026-12-19T08:30:00Z' },
  { id: 2, machine_id: 4, machine_code: 'TR-04', type: 'service', issue: 'Engine oil & filter change due soon', cost: 1800, status: 'done', reported_by: 'Pooja Verma', created_at: '2026-12-14T10:00:00Z' },
];

let nextToolRentalId = 10;
let TOOL_RENTALS = [
  {
    id: 1,
    machine_id: 11,
    tool_code: 'SP-05',
    tool_name: 'Power Sprayer',
    farmer_id: 103,
    farmer_name: 'Mahesh Yadav',
    farmer_phone: '9826011003',
    out_at: '2026-12-14T04:30:00Z',
    due_at: '2026-12-16T04:30:00Z',
    returned_at: null,
    days_booked: 2,
    late_days: 3,
    condition_out: 'Good working condition, full nozzle set',
    condition_in: null,
    deposit: 1000,
    late_fee: 0,
    damage_fee: 0,
    refund: 0,
    status: 'open',
  },
  {
    id: 2,
    machine_id: 12,
    tool_code: 'PM-02',
    tool_name: 'Water Pump',
    farmer_id: 101,
    farmer_name: 'Devendra Patidar',
    farmer_phone: '9826011001',
    out_at: '2026-12-10T04:30:00Z',
    due_at: '2026-12-12T04:30:00Z',
    returned_at: '2026-12-12T10:00:00Z',
    days_booked: 2,
    late_days: 0,
    condition_out: 'Clean pump body',
    condition_in: 'Returned clean, no damage',
    deposit: 1000,
    late_fee: 0,
    damage_fee: 0,
    refund: 1000,
    status: 'closed',
  },
];

let nextSmsId = 10;
let SMS_MESSAGES = [
  { id: 1, direction: 'out', phone: '9826011001', user_name: 'Devendra Patidar', text: 'आपकी सीड ड्रिल (SD-02 + TR-01) बुकिंग पक्की है। कतार #1, जॉब कोड: 4821।', status: 'sent', created_at: '2026-12-19T05:12:00Z' },
  { id: 2, direction: 'out', phone: '9826011002', user_name: 'Sunita Bai', text: 'कम्बाइन हार्वेस्टर CH-01 मरम्मत में है। कृपया ऐप में Keep / Reschedule / Cancel चुनें।', status: 'failed', created_at: '2026-12-19T08:46:00Z' },
  { id: 3, direction: 'in', phone: '9826011003', user_name: 'Mahesh Yadav', text: 'Kal subah seed drill milega kya?', status: 'received', created_at: '2026-12-19T06:14:00Z' },
];

let nextPaymentId = 10;
let PAYMENTS = [
  { id: 1, bill_id: 1, farmer_name: 'Devendra Patidar', amount: 2000, mode: 'upi', received_by: 'Pooja Verma', created_at: '2026-12-17T11:00:00Z' },
  { id: 2, bill_id: 3, farmer_name: 'Devendra Patidar', amount: 2700, mode: 'cash', received_by: 'Pooja Verma', created_at: '2026-12-08T14:00:00Z' },
];

// --- Phase 4 Operator Mock Fixtures (no prices exposed in operator job responses) ---
let OPERATOR_JOBS = [
  {
    id: 1,
    booking_id: 1,
    operator_id: 4,
    farmer_name: 'Devendra Patidar',
    farmer_phone: '9826011001',
    village_name: 'Depalpur',
    village_name_hi: 'देपालपुर',
    field_name: 'North Well Plot',
    acres: 3.5,
    machine_id: 7,
    machine_code: 'SD-02',
    tractor_code: 'TR-01',
    machine_type_name: 'Seed Drill',
    machine_type_name_hi: 'सीड ड्रिल',
    unit: 'acre',
    crop: 'Wheat',
    start_at: '2026-12-20T03:30:00Z',
    status: 'booked', // booked | in_progress | paused | done
    started_at: null,
    paused_at: null,
    pause_reason: null,
    ended_at: null,
    start_meter: null,
    end_meter: null,
    stuck_minutes: 0,
    acres_covered: null,
    photo_name: null,
    expected_job_code: '4821', // Checked server-side only, stripped before returning to operator UI
  },
  {
    id: 2,
    booking_id: 4,
    operator_id: 4,
    farmer_name: 'Devendra Patidar',
    farmer_phone: '9826011001',
    village_name: 'Depalpur',
    village_name_hi: 'देपालपुर',
    field_name: 'North Well Plot',
    acres: 3.5,
    machine_id: 9,
    machine_code: 'CH-02',
    tractor_code: null,
    machine_type_name: 'Combine Harvester',
    machine_type_name_hi: 'कम्बाइन हार्वेस्टर',
    unit: 'acre',
    crop: 'Wheat',
    start_at: '2026-12-21T04:00:00Z',
    status: 'booked',
    started_at: null,
    paused_at: null,
    pause_reason: null,
    ended_at: null,
    start_meter: null,
    end_meter: null,
    stuck_minutes: 0,
    acres_covered: null,
    photo_name: null,
    expected_job_code: '5502',
  },
  {
    id: 3,
    booking_id: 3,
    operator_id: 4,
    farmer_name: 'Devendra Patidar',
    farmer_phone: '9826011001',
    village_name: 'Depalpur',
    village_name_hi: 'देपालपुर',
    field_name: 'Canal Road Field',
    acres: 2.0,
    machine_id: 4,
    machine_code: 'TR-04',
    tractor_code: null,
    machine_type_name: 'Tractor + Rotavator',
    machine_type_name_hi: 'ट्रैक्टर + रोटावेटर',
    unit: 'hour',
    crop: 'Potato',
    start_at: '2026-12-17T04:00:00Z',
    status: 'done',
    started_at: '2026-12-17T04:00:00Z',
    paused_at: null,
    pause_reason: null,
    ended_at: '2026-12-17T08:36:00Z',
    start_meter: 120.0,
    end_meter: 124.6,
    stuck_minutes: 60,
    acres_covered: 2.0,
    photo_name: 'field-1904.jpg',
    expected_job_code: '1904',
  },
  {
    id: 4,
    booking_id: 2,
    operator_id: 6, // Assigned to another operator — confirms 404 isolation for Rameshwar
    farmer_name: 'Sunita Bai',
    farmer_phone: '9826011002',
    village_name: 'Sanwer',
    village_name_hi: 'सांवेर',
    field_name: 'Temple Side Khet',
    acres: 4.2,
    machine_id: 8,
    machine_code: 'CH-01',
    tractor_code: null,
    machine_type_name: 'Combine Harvester',
    machine_type_name_hi: 'कम्बाइन हार्वेस्टर',
    unit: 'acre',
    crop: 'Soybean',
    start_at: '2026-12-20T05:00:00Z',
    status: 'in_progress',
    started_at: '2026-12-20T05:00:00Z',
    paused_at: null,
    pause_reason: null,
    ended_at: null,
    start_meter: 612.0,
    end_meter: null,
    stuck_minutes: 0,
    acres_covered: null,
    photo_name: null,
    expected_job_code: '7319',
  },
];

let nextDieselId = 10;
let DIESEL_ENTRIES = [
  { id: 1, operator_id: 4, machine_id: 4, machine_code: 'TR-04', booking_id: 3, litres: 25, cost: 2375, added_by: 'Rameshwar Patidar', created_at: '2026-12-17T03:45:00Z' },
  { id: 2, operator_id: 6, machine_id: 8, machine_code: 'CH-01', booking_id: 2, litres: 40, cost: 3800, added_by: 'Vikram Solanki', created_at: '2026-12-19T04:15:00Z' },
];

// --- Phase 5 Owner & Admin Mock Fixtures ---
let FINANCES = [
  { id: 1, type: 'loan_emi', machine_code: 'CH-01', title: 'SBI Tractor & Harvester Loan EMI (Dec)', amount: 42000, due_date: '2026-12-28T00:00:00Z', status: 'pending' },
  { id: 2, type: 'loan_emi', machine_code: 'TR-04', title: 'HDFC Tractor Loan EMI (Nov)', amount: 18500, due_date: '2026-11-28T00:00:00Z', status: 'paid' },
  { id: 3, type: 'subsidy', machine_code: 'CH-02', title: 'MP Govt 40% Combine Harvester Subsidy Claim', amount: 640000, due_date: '2027-01-15T00:00:00Z', status: 'pending' },
];

let AUDIT_LOGS = [
  { id: 1, user_name: 'Rajesh Tiwari', module: 'permissions', record_id: 'staff', action: 'update', details: 'Enabled notifications.create for Staff', created_at: '2026-12-19T04:00:00Z' },
  { id: 2, user_name: 'Pooja Verma', module: 'bookings', record_id: '1', action: 'create', details: 'Booked SD-02 + TR-01 for Devendra Patidar', created_at: '2026-12-19T05:10:00Z' },
  { id: 3, user_name: 'Vikram Solanki', module: 'repairs', record_id: '1', action: 'create', details: 'Reported breakdown on CH-01 (thresher belt)', created_at: '2026-12-19T08:30:00Z' },
  { id: 4, user_name: 'Pooja Verma', module: 'payments', record_id: '1', action: 'create', details: 'Recorded ₹2,000 UPI payment on Bill #1', created_at: '2026-12-17T11:00:00Z' },
];

function sanitizeJobForClient(job) {
  // Never expose expected_job_code or pricing to the operator UI
  const { expected_job_code, ...safe } = job;
  return safe;
}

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
      const targetFarmer = body?.farmer_id
        ? FARMERS.find((f) => f.id === Number(body.farmer_id))
        : null;
      const farmerId = targetFarmer?.id || me.user.id;
      const farmerName = targetFarmer?.name || me.user.name;
      const farmerPhone = targetFarmer?.phone || me.user.phone;
      const queueNo = BOOKINGS.filter((b) => b.status === 'booked').length + 1;
      const jobCode = String(1000 + Math.floor(Math.random() * 9000));
      const newBooking = {
        id: nextBookingId++,
        farmer_id: farmerId,
        farmer_name: farmerName,
        farmer_phone: farmerPhone,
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
      // Auto-close callback when staff booked via "Book now" from the Callbacks screen
      if (body?.callback_id) {
        const cbIdx = CALLBACKS.findIndex((c) => c.id === Number(body.callback_id));
        if (cbIdx !== -1) CALLBACKS[cbIdx] = { ...CALLBACKS[cbIdx], status: 'closed' };
      }
      const textHi = `आपकी ${mt.name_hi} (${newBooking.machine_code}) बुकिंग पक्की है। कतार नंबर: ${queueNo}, जॉब कोड: ${jobCode}।`;
      const textEn = `Your ${mt.name} (${newBooking.machine_code}) booking is confirmed. Queue #${queueNo}, Job Code: ${jobCode}.`;
      NOTIFICATIONS = [
        {
          id: Date.now(),
          user_id: farmerId,
          booking_id: newBooking.id,
          type: 'confirm',
          text_hi: textHi,
          text_en: textEn,
          response: null,
          is_read: false,
          created_at: new Date().toISOString(),
        },
        ...NOTIFICATIONS,
      ];
      SMS_MESSAGES = [
        {
          id: nextSmsId++,
          direction: 'out',
          phone: farmerPhone,
          user_name: farmerName,
          text: textHi,
          status: 'sent',
          created_at: new Date().toISOString(),
        },
        ...SMS_MESSAGES,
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

  // SEND PAYMENT REMINDERS
  if (path === `${API_PATHS.bills}/remind` && upper === 'POST') {
    const perm = getPerm(me, 'payments');
    if (!perm?.can_create) return mockError(403, 'Not allowed to send reminders.');
    const dueBills = BILLS.filter((b) => b.due_amount > 0);
    const notifiedFarmerIds = new Set();
    dueBills.forEach((b) => {
      if (notifiedFarmerIds.has(b.farmer_id)) return;
      notifiedFarmerIds.add(b.farmer_id);
      const farmer = FARMERS.find((f) => f.id === b.farmer_id);
      const textHi = `आपके खाते में ₹${b.due_amount} बकाया हैं। कृपया नकद या UPI से भुगतान करें।`;
      const textEn = `You have ₹${b.due_amount} due in your khata balance. Please pay via Cash or UPI.`;
      NOTIFICATIONS = [
        { id: Date.now() + b.id, user_id: b.farmer_id, booking_id: null, type: 'reminder', text_hi: textHi, text_en: textEn, response: null, is_read: false, created_at: new Date().toISOString() },
        ...NOTIFICATIONS,
      ];
      if (farmer) {
        SMS_MESSAGES = [
          { id: nextSmsId++, direction: 'out', phone: farmer.phone, user_name: farmer.name, text: textHi, status: 'sent', created_at: new Date().toISOString() },
          ...SMS_MESSAGES,
        ];
      }
    });
    return { ok: true, count: notifiedFarmerIds.size };
  }

  // PAYMENTS
  if (path === API_PATHS.payments) {
    const perm = getPerm(me, 'payments');
    if (upper === 'GET') {
      if (!perm?.can_read) return mockError(403, 'Not allowed to view payments.');
      return PAYMENTS;
    }
    if (upper === 'POST') {
      if (!perm?.can_create) return mockError(403, 'Not allowed to record payments.');
      const bill = BILLS.find((b) => b.id === Number(body?.bill_id));
      if (!bill) return mockError(404, 'Bill not found.');
      const amt = Math.min(Number(body?.amount || 0), bill.due_amount);
      if (amt <= 0) return mockError(400, 'Enter a valid payment amount.');
      bill.paid_amount += amt;
      bill.due_amount -= amt;
      bill.status = bill.due_amount === 0 ? 'paid' : 'partly_paid';
      const farmer = FARMERS.find((f) => f.id === bill.farmer_id);
      const row = {
        id: nextPaymentId++,
        bill_id: bill.id,
        farmer_name: farmer?.name || `Farmer #${bill.farmer_id}`,
        amount: amt,
        mode: body?.mode === 'upi' ? 'upi' : 'cash',
        received_by: me.user.name,
        created_at: new Date().toISOString(),
      };
      PAYMENTS = [row, ...PAYMENTS];
      return { payment: row, bill };
    }
  }

  // CALLBACKS (v4 workflow: open oldest first, close, not_reachable increments tries)
  if (path === API_PATHS.callbacks) {
    const perm = getPerm(me, 'callbacks');
    if (upper === 'GET') {
      if (!perm?.can_read) return mockError(403, 'Not allowed to view callbacks.');
      const statusFilter = params?.status || 'open';
      const list = statusFilter === 'all' ? CALLBACKS : CALLBACKS.filter((c) => c.status === statusFilter);
      return [...list].sort((a, b) => new Date(a.created_at) - new Date(b.created_at));
    }
    if (upper === 'POST') {
      if (!perm?.can_create) return mockError(403, 'Not allowed to log callbacks.');
      const phone = normalizePhone(body?.phone);
      const existing = FARMERS.find((f) => f.phone === phone);
      const row = {
        id: nextCallbackId++,
        phone,
        farmer_id: existing?.id || null,
        farmer_name: existing?.name || null,
        note: String(body?.note || '').trim(),
        tries: 1,
        status: 'open',
        created_at: new Date().toISOString(),
      };
      CALLBACKS = [...CALLBACKS, row];
      return row;
    }
  }
  const cbMatch = path.match(/^\/api\/callbacks\/(\d+)\/(close|not_reachable)$/);
  if (cbMatch && upper === 'POST') {
    const perm = getPerm(me, 'callbacks');
    if (!perm?.can_update) return mockError(403, 'Not allowed to update callbacks.');
    const id = Number(cbMatch[1]);
    const action = cbMatch[2];
    const idx = CALLBACKS.findIndex((c) => c.id === id);
    if (idx === -1) return mockError(404, 'Callback not found.');
    if (action === 'close') {
      CALLBACKS[idx] = { ...CALLBACKS[idx], status: 'closed' };
    } else {
      CALLBACKS[idx] = { ...CALLBACKS[idx], tries: CALLBACKS[idx].tries + 1 };
    }
    return CALLBACKS[idx];
  }

  // FARMERS (list + 30-second quick create with optional first field)
  if (path === API_PATHS.farmers) {
    const perm = getPerm(me, 'farmers');
    if (upper === 'GET') {
      if (!perm?.can_read) return mockError(403, 'Not allowed to view farmers.');
      const q = String(params?.q || '').trim().toLowerCase();
      if (!q) return FARMERS;
      return FARMERS.filter(
        (f) => f.name.toLowerCase().includes(q) || f.phone.includes(q) || (f.village_name || '').toLowerCase().includes(q)
      );
    }
    if (upper === 'POST') {
      if (!perm?.can_create) return mockError(403, 'Not allowed to create farmers.');
      const phone = normalizePhone(body?.phone);
      const village = VILLAGES.find((v) => v.id === Number(body?.village_id)) || VILLAGES[0];
      const newFarmer = {
        id: nextFarmerId++,
        name: String(body?.name || '').trim(),
        name_hi: String(body?.name || '').trim(),
        phone,
        village_id: village.id,
        village_name: village.name,
        village_name_hi: village.name_hi,
        group_discount_pct: 0,
        is_active: true,
      };
      FARMERS = [newFarmer, ...FARMERS];
      if (body?.field_name && Number(body?.input_value) > 0) {
        const unit = body?.input_unit === 'bigha' ? 'bigha' : 'acre';
        const acres = unit === 'bigha' ? Number((Number(body.input_value) * village.bigha_to_acre).toFixed(2)) : Number(Number(body.input_value).toFixed(2));
        FIELDS = [
          {
            id: nextFieldId++,
            farmer_id: newFarmer.id,
            village_id: village.id,
            village_name: village.name,
            village_name_hi: village.name_hi,
            name: String(body.field_name).trim(),
            acres,
            updated_at: new Date().toISOString(),
          },
          ...FIELDS,
        ];
      }
      return newFarmer;
    }
  }

  // MACHINES
  if (path === API_PATHS.machines && upper === 'GET') {
    const perm = getPerm(me, 'machines');
    if (!perm?.can_read) return mockError(403, 'Not allowed to view machines.');
    return MACHINES;
  }
  const machineMatch = path.match(/^\/api\/machines\/(\d+)$/);
  if (machineMatch && upper === 'PATCH') {
    const perm = getPerm(me, 'machines');
    if (!perm?.can_update) return mockError(403, 'Not allowed to update machines.');
    const id = Number(machineMatch[1]);
    const idx = MACHINES.findIndex((m) => m.id === id);
    if (idx === -1) return mockError(404, 'Machine not found.');
    const nextDue = body?.mark_serviced ? MACHINES[idx].engine_hours + 200 : MACHINES[idx].service_due_at_hours;
    MACHINES[idx] = {
      ...MACHINES[idx],
      status: body?.status || MACHINES[idx].status,
      service_due_at_hours: nextDue,
      service_warning: body?.mark_serviced ? false : MACHINES[idx].service_warning,
    };
    return MACHINES[idx];
  }

  // OPERATORS LEAVE
  if (path === `${API_PATHS.users}/operators` && upper === 'GET') {
    return OPERATORS;
  }
  const opLeaveMatch = path.match(/^\/api\/users\/(\d+)\/leave$/);
  if (opLeaveMatch && upper === 'PATCH') {
    const perm = getPerm(me, 'machines');
    if (!perm?.can_update) return mockError(403, 'Not allowed to update operator leave.');
    const id = Number(opLeaveMatch[1]);
    const idx = OPERATORS.findIndex((o) => o.id === id);
    if (idx === -1) return mockError(404, 'Operator not found.');
    OPERATORS[idx] = { ...OPERATORS[idx], on_leave: Boolean(body?.on_leave) };
    return OPERATORS[idx];
  }

  // REPAIRS
  if (path === API_PATHS.repairs) {
    const perm = getPerm(me, 'repairs');
    if (upper === 'GET') {
      if (!perm?.can_read) return mockError(403, 'Not allowed to view repairs.');
      return REPAIRS;
    }
    if (upper === 'POST') {
      if (!perm?.can_create) return mockError(403, 'Not allowed to log repairs.');
      const m = MACHINES.find((x) => x.id === Number(body?.machine_id));
      if (!m) return mockError(404, 'Machine not found.');
      m.status = 'in_repair';
      const row = {
        id: nextRepairId++,
        machine_id: m.id,
        machine_code: m.code,
        type: body?.type === 'service' ? 'service' : 'breakdown',
        issue: String(body?.issue || '').trim(),
        cost: Number(body?.cost || 0),
        status: 'open',
        reported_by: me.user.name,
        created_at: new Date().toISOString(),
      };
      REPAIRS = [row, ...REPAIRS];
      return row;
    }
  }
  const repairDoneMatch = path.match(/^\/api\/repairs\/(\d+)\/done$/);
  if (repairDoneMatch && upper === 'POST') {
    const perm = getPerm(me, 'repairs');
    if (!perm?.can_update) return mockError(403, 'Not allowed to update repairs.');
    const id = Number(repairDoneMatch[1]);
    const idx = REPAIRS.findIndex((r) => r.id === id);
    if (idx === -1) return mockError(404, 'Repair not found.');
    REPAIRS[idx] = { ...REPAIRS[idx], status: 'done', cost: body?.cost !== undefined ? Number(body.cost) : REPAIRS[idx].cost };
    const m = MACHINES.find((x) => x.id === REPAIRS[idx].machine_id);
    if (m) m.status = 'available';
    return REPAIRS[idx];
  }

  // TOOLS COUNTER
  if (path === API_PATHS.tools && upper === 'GET') {
    const perm = getPerm(me, 'tools');
    if (!perm?.can_read) return mockError(403, 'Not allowed to view tools.');
    return {
      tools: MACHINES.filter((m) => m.is_tool),
      rentals: TOOL_RENTALS,
    };
  }
  if (path === `${API_PATHS.tools}/checkout` && upper === 'POST') {
    const perm = getPerm(me, 'tools');
    if (!perm?.can_create) return mockError(403, 'Not allowed to check out tools.');
    const tool = MACHINES.find((m) => m.id === Number(body?.machine_id) && m.is_tool);
    const farmer = FARMERS.find((f) => f.id === Number(body?.farmer_id));
    if (!tool || !farmer) return mockError(404, 'Tool or farmer not found.');
    tool.status = 'busy';
    const daysBooked = Math.max(1, Number(body?.days_booked || 1));
    const now = new Date();
    const due = new Date(now.getTime() + daysBooked * 86400000);
    const row = {
      id: nextToolRentalId++,
      machine_id: tool.id,
      tool_code: tool.code,
      tool_name: tool.type_name,
      farmer_id: farmer.id,
      farmer_name: farmer.name,
      farmer_phone: farmer.phone,
      out_at: now.toISOString(),
      due_at: due.toISOString(),
      returned_at: null,
      days_booked: daysBooked,
      late_days: 0,
      condition_out: String(body?.condition_out || 'Good'),
      condition_in: null,
      deposit: 1000,
      late_fee: 0,
      damage_fee: 0,
      refund: 0,
      status: 'open',
    };
    TOOL_RENTALS = [row, ...TOOL_RENTALS];
    return row;
  }
  const checkinMatch = path.match(/^\/api\/tools\/rentals\/(\d+)\/checkin$/);
  if (checkinMatch && upper === 'POST') {
    const perm = getPerm(me, 'tools');
    if (!perm?.can_update) return mockError(403, 'Not allowed to check in tools.');
    const id = Number(checkinMatch[1]);
    const idx = TOOL_RENTALS.findIndex((r) => r.id === id);
    if (idx === -1) return mockError(404, 'Tool rental not found.');
    const rental = TOOL_RENTALS[idx];
    const damageFee = Math.max(0, Number(body?.damage_fee || 0));
    const rent = rental.days_booked * 300;
    const lateFee = rental.late_days * 300;
    const totalDeductions = lateFee + damageFee;
    const refund = Math.max(0, rental.deposit - totalDeductions);
    const extraToKhata = Math.max(0, totalDeductions - rental.deposit);
    TOOL_RENTALS[idx] = {
      ...rental,
      returned_at: new Date().toISOString(),
      condition_in: String(body?.condition_in || 'Returned'),
      late_fee: lateFee,
      damage_fee: damageFee,
      refund,
      status: 'closed',
    };
    const tool = MACHINES.find((m) => m.id === rental.machine_id);
    if (tool) tool.status = 'available';
    if (extraToKhata > 0) {
      BILLS.unshift({
        id: Date.now(),
        farmer_id: rental.farmer_id,
        booking_id: null,
        description: `${rental.tool_name} (${rental.tool_code}) — extra late/damage after ₹1,000 deposit`,
        description_hi: `${rental.tool_name} (${rental.tool_code}) — ₹1,000 जमा के बाद अतिरिक्त शुल्क`,
        meter_start: null,
        meter_end: null,
        stuck_hours: 0,
        qty: rental.days_booked,
        unit: 'day',
        rate: 300,
        discount: 0,
        late_fee: lateFee,
        damage_fee: damageFee,
        deposit_adjusted: rental.deposit,
        gst_amount: 0,
        amount: extraToKhata,
        paid_amount: 0,
        due_amount: extraToKhata,
        status: 'unpaid',
        created_at: new Date().toISOString(),
      });
    }
    return {
      rental: TOOL_RENTALS[idx],
      settlement: { rent, late_fee: lateFee, damage_fee: damageFee, deposit: rental.deposit, refund, extra_to_khata: extraToKhata },
    };
  }

  // RAIN ALERT (targets selected villages & date)
  if (path === API_PATHS.rainAlert && upper === 'POST') {
    const perm = getPerm(me, 'notifications');
    if (!perm?.can_create) return mockError(403, 'Not allowed to send rain alerts.');
    const villageNames = body?.village_names || [];
    const targetBookings = BOOKINGS.filter(
      (b) => b.status === 'booked' && (!villageNames.length || villageNames.includes(b.village_name))
    );
    targetBookings.forEach((b) => {
      b.delay_flag = 'rain';
      const textHi = `${b.village_name_hi} में ${body?.date || ''} को बारिश की संभावना है। बुकिंग #${b.id} के लिए रखें / समय बदलें / रद्द करें चुनें।`;
      const textEn = `Rain expected in ${b.village_name} on ${body?.date || ''}. Choose Keep / Reschedule / Cancel for booking #${b.id}.`;
      NOTIFICATIONS = [
        { id: Date.now() + b.id, user_id: b.farmer_id, booking_id: b.id, type: 'rain', text_hi: textHi, text_en: textEn, response: null, is_read: false, created_at: new Date().toISOString() },
        ...NOTIFICATIONS,
      ];
      SMS_MESSAGES = [
        { id: nextSmsId++, direction: 'out', phone: b.farmer_phone, user_name: b.farmer_name, text: textHi, status: 'sent', created_at: new Date().toISOString() },
        ...SMS_MESSAGES,
      ];
    });
    return { ok: true, count: targetBookings.length, bookings: targetBookings.map((b) => ({ id: b.id, farmer_name: b.farmer_name, village: b.village_name })) };
  }

  // SEND TARGETED MESSAGE (creates notifications + sms_messages)
  if (path === API_PATHS.sendMessage && upper === 'POST') {
    const perm = getPerm(me, 'notifications');
    if (!perm?.can_create) return mockError(403, 'Not allowed to send messages.');
    let recipients = [];
    if (body?.target_type === 'farmer') {
      const f = FARMERS.find((x) => x.id === Number(body.farmer_id));
      if (f) recipients = [f];
    } else if (body?.target_type === 'village') {
      recipients = FARMERS.filter((f) => f.village_id === Number(body.village_id));
    } else if (body?.target_type === 'booking') {
      const b = BOOKINGS.find((x) => x.id === Number(body.booking_id));
      if (b) recipients = [{ id: b.farmer_id, name: b.farmer_name, phone: b.farmer_phone }];
    }
    recipients.forEach((r, idx) => {
      NOTIFICATIONS = [
        {
          id: Date.now() + idx,
          user_id: r.id,
          booking_id: body?.booking_id ? Number(body.booking_id) : null,
          type: body?.type || 'custom',
          text_hi: body?.text_hi || '',
          text_en: body?.text_en || '',
          response: null,
          is_read: false,
          created_at: new Date().toISOString(),
        },
        ...NOTIFICATIONS,
      ];
      SMS_MESSAGES = [
        {
          id: nextSmsId++,
          direction: 'out',
          phone: r.phone,
          user_name: r.name,
          text: body?.text_hi || body?.text_en || '',
          status: 'sent',
          created_at: new Date().toISOString(),
        },
        ...SMS_MESSAGES,
      ];
    });
    return { ok: true, sent_count: recipients.length };
  }

  // SMS MESSAGES LOG
  if (path === API_PATHS.smsMessages && upper === 'GET') {
    const perm = getPerm(me, 'logs');
    if (!perm?.can_read) return mockError(403, 'Not allowed to view SMS logs.');
    return [...SMS_MESSAGES].sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
  }

  // --- Phase 4 Operator Jobs ---
  if (path === API_PATHS.jobs && upper === 'GET') {
    const perm = getPerm(me, 'jobs');
    if (!perm?.can_read) return mockError(403, 'Not allowed to view jobs.');
    const rows = perm.scope === 'own' ? OPERATOR_JOBS.filter((j) => j.operator_id === me.user.id) : OPERATOR_JOBS;
    return rows.map(sanitizeJobForClient);
  }

  const jobMatch = path.match(/^\/api\/jobs\/(\d+)(\/(start|pause|resume|end))?$/);
  if (jobMatch) {
    const id = Number(jobMatch[1]);
    const action = jobMatch[3];
    const perm = getPerm(me, 'jobs');
    const idx = OPERATOR_JOBS.findIndex((j) => j.id === id);
    if (idx === -1) return mockError(404, 'Job not found.');
    if (perm?.scope === 'own' && OPERATOR_JOBS[idx].operator_id !== me.user.id) {
      return mockError(404, 'Job not found or outside your access scope.');
    }
    if (!action && upper === 'GET') {
      if (!perm?.can_read) return mockError(403, 'Not allowed to view jobs.');
      return sanitizeJobForClient(OPERATOR_JOBS[idx]);
    }
    if (!perm?.can_update) return mockError(403, 'Not allowed to update jobs.');
    const job = OPERATOR_JOBS[idx];

    if (action === 'start' && upper === 'POST') {
      const startMeter = Number(body?.start_meter || 0);
      if (Number.isNaN(startMeter) || startMeter < 0) return mockError(400, 'Enter a valid start hour meter.');
      job.status = 'in_progress';
      job.started_at = new Date().toISOString();
      job.start_meter = startMeter;
      const b = BOOKINGS.find((x) => x.id === job.booking_id);
      if (b) b.status = 'in_progress';
      return sanitizeJobForClient(job);
    }

    if (action === 'pause' && upper === 'POST') {
      job.status = 'paused';
      job.paused_at = new Date().toISOString();
      job.pause_reason = body?.reason === 'breakdown' ? 'breakdown' : 'stuck';
      return sanitizeJobForClient(job);
    }

    if (action === 'resume' && upper === 'POST') {
      if (job.paused_at) {
        const pausedMins = Math.max(1, Math.round((Date.now() - new Date(job.paused_at).getTime()) / 60000));
        job.stuck_minutes = (job.stuck_minutes || 0) + pausedMins;
      }
      job.paused_at = null;
      job.pause_reason = null;
      job.status = 'in_progress';
      return sanitizeJobForClient(job);
    }

    if (action === 'end' && upper === 'POST') {
      const enteredCode = String(body?.job_code || '').trim();
      if (enteredCode !== String(job.expected_job_code)) {
        return mockError(400, 'Invalid 4-digit job code. Please check with the farmer.');
      }
      const endMeter = Number(body?.end_meter || job.start_meter || 0);
      if (endMeter < Number(job.start_meter || 0)) {
        return mockError(400, 'End hour meter cannot be less than start meter.');
      }
      const acresCovered = Number(body?.acres_covered || job.acres || 0);
      const extraStuckMins = Number(body?.stuck_minutes ?? job.stuck_minutes ?? 0);
      job.status = 'done';
      job.ended_at = new Date().toISOString();
      job.end_meter = endMeter;
      job.acres_covered = acresCovered;
      job.stuck_minutes = extraStuckMins;
      job.photo_name = body?.photo_name || job.photo_name;

      // Update booking & machine engine hours
      const booking = BOOKINGS.find((x) => x.id === job.booking_id);
      if (booking) booking.status = 'done';
      const machine = MACHINES.find((m) => m.id === job.machine_id);
      if (machine) {
        const runHrs = Math.max(0, endMeter - Number(job.start_meter || 0));
        machine.engine_hours = Number((machine.engine_hours + runHrs).toFixed(1));
        machine.status = 'available';
        if (machine.service_due_at_hours - machine.engine_hours <= 10) {
          machine.service_warning = true;
        }
      }

      // Generate automatic bill (server-side math only, GST always ₹0)
      if (booking) {
        const stuckHrs = Number((extraStuckMins / 60).toFixed(2));
        const billQty =
          booking.unit === 'hour'
            ? Number(Math.max(0, endMeter - Number(job.start_meter || 0) - stuckHrs).toFixed(2))
            : acresCovered;
        const gross = Math.round(billQty * booking.rate);
        BILLS.unshift({
          id: Date.now(),
          farmer_id: booking.farmer_id,
          booking_id: booking.id,
          description: `${booking.machine_type_name} (${booking.machine_code}) — ${booking.field_name}`,
          description_hi: `${booking.machine_type_name_hi} (${booking.machine_code}) — ${booking.field_name}`,
          meter_start: job.start_meter,
          meter_end: endMeter,
          stuck_hours: stuckHrs,
          qty: billQty,
          unit: booking.unit,
          rate: booking.rate,
          discount: 0,
          gst_amount: 0,
          amount: gross,
          paid_amount: 0,
          due_amount: gross,
          status: 'unpaid',
          created_at: new Date().toISOString(),
        });
      }

      return { job: sanitizeJobForClient(job), bill_generated: true };
    }
  }

  // DIESEL ENTRIES
  if (path === API_PATHS.diesel) {
    const perm = getPerm(me, 'diesel');
    if (upper === 'GET') {
      if (!perm?.can_read) return mockError(403, 'Not allowed to view diesel entries.');
      const rows = perm.scope === 'own' ? DIESEL_ENTRIES.filter((d) => d.operator_id === me.user.id) : DIESEL_ENTRIES;
      return [...rows].sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
    }
    if (upper === 'POST') {
      if (!perm?.can_create) return mockError(403, 'Not allowed to log diesel.');
      const machine = MACHINES.find((m) => m.id === Number(body?.machine_id));
      const row = {
        id: nextDieselId++,
        operator_id: me.user.id,
        machine_id: Number(body?.machine_id),
        machine_code: machine?.code || body?.machine_code || 'TR-01',
        booking_id: body?.booking_id ? Number(body.booking_id) : null,
        litres: Number(body?.litres || 0),
        cost: Number(body?.cost || 0),
        added_by: me.user.name,
        created_at: new Date().toISOString(),
      };
      DIESEL_ENTRIES = [row, ...DIESEL_ENTRIES];
      return row;
    }
  }

  // Allow operators basic fleet list lookup for Diesel & Breakdown dropdowns
  if (path === `${API_PATHS.machines}/picker` && upper === 'GET') {
    return MACHINES.filter((m) => !m.is_tool).map((m) => ({
      id: m.id,
      code: m.code,
      type_name: m.type_name,
      type_name_hi: m.type_name_hi,
      status: m.status,
    }));
  }

  // --- Phase 5 Owner Reports ---
  if (path === API_PATHS.reports && upper === 'GET') {
    const perm = getPerm(me, 'reports');
    if (!perm?.can_read) return mockError(403, 'Not allowed to view reports.');
    const period = params?.period || 'season';
    const scale = period === 'today' ? 0.08 : period === 'week' ? 0.28 : 1;
    const perMachine = [
      { code: 'TR-01', name: 'Tractor + Rotavator', income: Math.round(48000 * scale), diesel: Math.round(12500 * scale), repairs: Math.round(2500 * scale), op_pay: Math.round(5760 * scale), hours: Number((48 * scale).toFixed(1)), utilization: period === 'today' ? 65 : 74, idle: false },
      { code: 'TR-02', name: 'Tractor + Rotavator', income: Math.round(36000 * scale), diesel: Math.round(9200 * scale), repairs: Math.round(1200 * scale), op_pay: Math.round(4320 * scale), hours: Number((36 * scale).toFixed(1)), utilization: period === 'today' ? 40 : 55, idle: false },
      { code: 'TR-04', name: 'Tractor + Rotavator', income: Math.round(41600 * scale), diesel: Math.round(11000 * scale), repairs: Math.round(1800 * scale), op_pay: Math.round(4990 * scale), hours: Number((41.6 * scale).toFixed(1)), utilization: 64, idle: false },
      { code: 'TR-05', name: 'Tractor + Rotavator', income: Math.round(2000 * scale), diesel: Math.round(800 * scale), repairs: 0, op_pay: Math.round(240 * scale), hours: Number((2 * scale).toFixed(1)), utilization: 8, idle: true },
      { code: 'SD-01', name: 'Seed Drill', income: Math.round(27000 * scale), diesel: 0, repairs: Math.round(600 * scale), op_pay: Math.round(3600 * scale), hours: Number((30 * scale).toFixed(1)), utilization: 52, idle: false },
      { code: 'SD-02', name: 'Seed Drill', income: Math.round(31500 * scale), diesel: 0, repairs: Math.round(400 * scale), op_pay: Math.round(4200 * scale), hours: Number((35 * scale).toFixed(1)), utilization: 61, idle: false },
      { code: 'CH-01', name: 'Combine Harvester', income: Math.round(94000 * scale), diesel: Math.round(19000 * scale), repairs: Math.round(4200 * scale), op_pay: Math.round(6110 * scale), hours: Number((47 * scale).toFixed(1)), utilization: 78, idle: false },
      { code: 'CH-02', name: 'Combine Harvester', income: Math.round(62000 * scale), diesel: Math.round(14500 * scale), repairs: Math.round(1500 * scale), op_pay: Math.round(4030 * scale), hours: Number((31 * scale).toFixed(1)), utilization: 54, idle: false },
      { code: 'SR-01', name: 'Straw Reaper', income: 0, diesel: 0, repairs: 0, op_pay: 0, hours: 0, utilization: 0, idle: true },
    ].map((m) => {
      const cost = m.diesel + m.repairs + m.op_pay;
      return { ...m, cost, profit: m.income - cost };
    });

    const totalIncome = perMachine.reduce((s, m) => s + m.income, 0);
    const totalDiesel = perMachine.reduce((s, m) => s + m.diesel, 0);
    const totalRepairs = perMachine.reduce((s, m) => s + m.repairs, 0);
    const totalOpPay = perMachine.reduce((s, m) => s + m.op_pay, 0);
    const emiPaid = FINANCES.filter((f) => f.type === 'loan_emi' && f.status === 'paid').reduce((s, f) => s + f.amount, 0);
    const emiScaled = period === 'season' ? emiPaid : 0;
    const totalCost = totalDiesel + totalRepairs + totalOpPay + emiScaled;

    const dues = BILLS.filter((b) => b.due_amount > 0)
      .map((b) => {
        const f = FARMERS.find((x) => x.id === b.farmer_id);
        return {
          bill_id: b.id,
          farmer_name: f?.name || `Farmer #${b.farmer_id}`,
          village: f?.village_name || 'Indore',
          due_amount: b.due_amount,
          created_at: b.created_at,
        };
      })
      .sort((a, b) => new Date(a.created_at) - new Date(b.created_at));

    const operatorPay = OPERATORS.map((op, i) => {
      const hrs = Number(((i === 0 ? 48 : i === 1 ? 47 : i === 2 ? 24 : 31) * scale).toFixed(1));
      return { id: op.id, name: op.name, hours: hrs, hourly_wage: op.hourly_wage, pay: Math.round(hrs * op.hourly_wage) };
    });

    const toolsSummary = {
      deposits_held: TOOL_RENTALS.filter((r) => r.status === 'open').reduce((s, r) => s + r.deposit, 0),
      late_returns: TOOL_RENTALS.filter((r) => r.late_days > 0).length,
      damage_collected: TOOL_RENTALS.reduce((s, r) => s + (r.damage_fee || 0), 0),
    };

    return {
      period,
      pnl: { income: totalIncome, diesel: totalDiesel, repairs: totalRepairs, operator_pay: totalOpPay, emis_paid: emiScaled, total_cost: totalCost, profit: totalIncome - totalCost },
      total_dues: dues.reduce((s, d) => s + d.due_amount, 0),
      per_machine: perMachine,
      dues,
      operator_pay: operatorPay,
      tools_summary: toolsSummary,
    };
  }

  // FINANCES (Loans/EMIs & 40% Harvester Subsidy)
  if (path === API_PATHS.finances && upper === 'GET') {
    const perm = getPerm(me, 'finances');
    if (!perm?.can_read) return mockError(403, 'Not allowed to view finances.');
    return FINANCES;
  }
  const finMatch = path.match(/^\/api\/finances\/(\d+)$/);
  if (finMatch && upper === 'PATCH') {
    const perm = getPerm(me, 'finances');
    if (!perm?.can_update) return mockError(403, 'Not allowed to update finances.');
    const id = Number(finMatch[1]);
    const idx = FINANCES.findIndex((f) => f.id === id);
    if (idx === -1) return mockError(404, 'Finance record not found.');
    FINANCES[idx] = { ...FINANCES[idx], status: body?.status || FINANCES[idx].status };
    AUDIT_LOGS.unshift({ id: Date.now(), user_name: me.user.name, module: 'finances', record_id: String(id), action: 'update', details: `Marked ${FINANCES[idx].title} as ${FINANCES[idx].status}`, created_at: new Date().toISOString() });
    return FINANCES[idx];
  }

  // ADMIN USERS
  if (path === API_PATHS.users) {
    const perm = getPerm(me, 'users');
    if (upper === 'GET') {
      if (!perm?.can_read) return mockError(403, 'Not allowed to view users.');
      return Object.values(MOCK_USERS).map(({ me: u }) => ({
        id: u.user.id,
        name: u.user.name,
        phone: u.user.phone,
        village: u.user.village,
        role: u.role.name,
        is_active: u.user.is_active,
      }));
    }
    if (upper === 'POST') {
      if (!perm?.can_create) return mockError(403, 'Not allowed to create users.');
      const phone = normalizePhone(body?.phone);
      const roleName = body?.role || 'staff';
      const templateUser = Object.values(MOCK_USERS).find((x) => x.me.role.name === roleName);
      MOCK_USERS[phone] = {
        password: body?.password || 'password',
        me: {
          user: { id: Date.now(), name: String(body?.name || '').trim(), name_hi: String(body?.name || '').trim(), phone, village: body?.village || 'Indore', preferred_lang: roleName === 'farmer' || roleName === 'operator' ? 'hi' : 'en', is_active: true },
          role: templateUser ? templateUser.me.role : { id: 3, name: roleName },
          permissions: templateUser ? JSON.parse(JSON.stringify(templateUser.me.permissions)) : [],
        },
      };
      AUDIT_LOGS.unshift({ id: Date.now(), user_name: me.user.name, module: 'users', record_id: phone, action: 'create', details: `Created ${roleName} user ${body?.name}`, created_at: new Date().toISOString() });
      return { ok: true, phone };
    }
  }
  const userMatch = path.match(/^\/api\/users\/(\d+)$/);
  if (userMatch && upper === 'PATCH') {
    const perm = getPerm(me, 'users');
    if (!perm?.can_update) return mockError(403, 'Not allowed to edit users.');
    const targetId = Number(userMatch[1]);
    const entry = Object.values(MOCK_USERS).find((x) => x.me.user.id === targetId);
    if (!entry) return mockError(404, 'User not found.');
    if (body?.is_active !== undefined) entry.me.user.is_active = Boolean(body.is_active);
    if (body?.role && body.role !== entry.me.role.name) {
      const tmpl = Object.values(MOCK_USERS).find((x) => x.me.role.name === body.role);
      if (tmpl) {
        entry.me.role = tmpl.me.role;
        entry.me.permissions = JSON.parse(JSON.stringify(tmpl.me.permissions));
      }
    }
    AUDIT_LOGS.unshift({ id: Date.now(), user_name: me.user.name, module: 'users', record_id: String(targetId), action: 'update', details: `Updated user ${entry.me.user.name}`, created_at: new Date().toISOString() });
    return entry.me.user;
  }

  // LIVE RBAC PERMISSIONS MATRIX
  if (path === API_PATHS.permissions && upper === 'GET') {
    const perm = getPerm(me, 'permissions');
    if (!perm?.can_read) return mockError(403, 'Not allowed to view permissions.');
    const roleNames = ['admin', 'owner', 'staff', 'operator', 'farmer'];
    const roles = {};
    roleNames.forEach((rn) => {
      const sample = Object.values(MOCK_USERS).find((x) => x.me.role.name === rn);
      const map = new Map((sample?.me.permissions || []).map((row) => [row.module, row]));
      roles[rn] = ALL_MODULES.map((m) => map.get(m) || p(m, 0, 0, 0, 0, rn === 'farmer' || rn === 'operator' ? 'own' : 'all'));
    });
    return { modules: ALL_MODULES, roles };
  }
  const permRoleMatch = path.match(/^\/api\/permissions\/([a-z]+)$/);
  if (permRoleMatch && upper === 'PUT') {
    const perm = getPerm(me, 'permissions');
    if (!perm?.can_update) return mockError(403, 'Not allowed to edit permissions.');
    const roleName = permRoleMatch[1];
    const nextRows = Array.isArray(body?.permissions) ? body.permissions : [];
    // Prevent admin from locking themselves out of permissions
    const sanitized = nextRows.map((row) =>
      roleName === 'admin' && row.module === 'permissions'
        ? { ...row, can_read: true, can_update: true, scope: 'all' }
        : row
    );
    Object.values(MOCK_USERS).forEach((entry) => {
      if (entry.me.role.name === roleName) {
        entry.me.permissions = JSON.parse(JSON.stringify(sanitized));
      }
    });
    AUDIT_LOGS.unshift({ id: Date.now(), user_name: me.user.name, module: 'permissions', record_id: roleName, action: 'update', details: `Updated DB permissions for role "${roleName}"`, created_at: new Date().toISOString() });
    return { ok: true, role: roleName, permissions: sanitized };
  }

  // AUDIT LOGS & SYSTEM STATUS
  if (path === API_PATHS.auditLogs && upper === 'GET') {
    const perm = getPerm(me, 'logs');
    if (!perm?.can_read) return mockError(403, 'Not allowed to view audit logs.');
    return AUDIT_LOGS;
  }
  if (path === API_PATHS.systemStatus && upper === 'GET') {
    const perm = getPerm(me, 'logs');
    if (!perm?.can_read) return mockError(403, 'Not allowed to view system status.');
    return {
      db_connected: true,
      users_count: Object.keys(MOCK_USERS).length,
      bookings_today: BOOKINGS.length,
      machines_in_repair: MACHINES.filter((m) => m.status === 'in_repair').length,
      failed_sms_count: SMS_MESSAGES.filter((s) => s.status === 'failed').length,
      open_callbacks: CALLBACKS.filter((c) => c.status === 'open').length,
    };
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
