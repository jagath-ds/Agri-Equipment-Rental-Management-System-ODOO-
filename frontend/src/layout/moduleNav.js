// Maps v4 DB permission modules to sidebar entries and routes (zero hard-coded role checks).
import {
  Bell,
  CalendarCheck,
  CalendarRange,
  ClipboardList,
  Fuel,
  Hammer,
  Landmark,
  LayoutDashboard,
  MapPin,
  PhoneCall,
  Receipt,
  ScrollText,
  Send,
  Settings,
  ShieldCheck,
  Tractor,
  UserCog,
  Users,
  Wallet,
  Wrench,
} from 'lucide-react';

/**
 * Navigation item definitions gated purely by /api/me permissions.
 * optional `requireAction` and `requireAllScope` keep extra views strictly permission-driven.
 */
export const NAV_ITEMS = [
  { key: 'dashboard', module: 'reports', path: '/dashboard', labelKey: 'nav.modules.dashboard', icon: LayoutDashboard, section: 'workspace', requireAllScope: true },
  { key: 'callbacks', module: 'callbacks', path: '/callbacks', labelKey: 'nav.modules.callbacks', icon: PhoneCall, section: 'workspace' },
  { key: 'bookings', module: 'bookings', path: '/bookings', labelKey: 'nav.modules.bookings', icon: CalendarCheck, section: 'workspace' },
  { key: 'schedule', module: 'bookings', path: '/schedule', labelKey: 'nav.modules.schedule', icon: CalendarRange, section: 'operations', requireAllScope: true },
  { key: 'jobs', module: 'jobs', path: '/jobs', labelKey: 'nav.modules.jobs', icon: ClipboardList, section: 'operations' },
  { key: 'fields', module: 'fields', path: '/fields', labelKey: 'nav.modules.fields', icon: MapPin, section: 'workspace' },
  { key: 'farmers', module: 'farmers', path: '/farmers', labelKey: 'nav.modules.farmers', icon: Users, section: 'operations', requireAllScope: true },
  { key: 'machines', module: 'machines', path: '/machines', labelKey: 'nav.modules.machines', icon: Tractor, section: 'fleet', requireAllScope: true },
  { key: 'tools', module: 'tools', path: '/tools', labelKey: 'nav.modules.tools', icon: Hammer, section: 'fleet', requireAllScope: true },
  { key: 'diesel', module: 'diesel', path: '/diesel', labelKey: 'nav.modules.diesel', icon: Fuel, section: 'fleet' },
  { key: 'repairs', module: 'repairs', path: '/repairs', labelKey: 'nav.modules.repairs', icon: Wrench, section: 'fleet' },
  { key: 'bills', module: 'bills', path: '/bills', labelKey: 'nav.modules.bills', icon: Receipt, section: 'finance' },
  { key: 'payments', module: 'payments', path: '/payments', labelKey: 'nav.modules.payments', icon: Wallet, section: 'finance', requireAllScope: true },
  { key: 'finances', module: 'finances', path: '/finances', labelKey: 'nav.modules.finances', icon: Landmark, section: 'finance', requireAllScope: true },
  { key: 'notifications', module: 'notifications', path: '/notifications', labelKey: 'nav.modules.notifications', icon: Bell, section: 'messages' },
  { key: 'sendMessages', module: 'notifications', path: '/send-messages', labelKey: 'nav.modules.sendMessages', icon: Send, section: 'messages', requireAction: 'create', requireAllScope: true },
  { key: 'users', module: 'users', path: '/admin/users', labelKey: 'nav.modules.users', icon: UserCog, section: 'admin', requireAllScope: true },
  { key: 'setup', module: 'machines', path: '/admin/setup', labelKey: 'nav.modules.setup', icon: Settings, section: 'admin', requireAction: 'create', requireAllScope: true },
  { key: 'permissions', module: 'permissions', path: '/admin/permissions', labelKey: 'nav.modules.permissions', icon: ShieldCheck, section: 'admin', requireAllScope: true },
  { key: 'logs', module: 'logs', path: '/admin/logs', labelKey: 'nav.modules.logs', icon: ScrollText, section: 'admin', requireAllScope: true },
];

export const SECTION_ORDER = ['workspace', 'operations', 'fleet', 'finance', 'messages', 'admin'];
