# Dharti Agri Rentals — Frontend (v4)

Single-app, permission-driven React + Vite + Tailwind CSS frontend for **Dharti Agri Rentals** (Odoo x Makeaton 24-hour hackathon, Member 4).

One login screen, one shared layout, and one codebase serve all **5 roles** (`admin`, `owner`, `staff`, `operator`, `farmer`). The sidebar menu, route access, and Add/Edit/Delete buttons are driven dynamically by `GET /api/me` permissions stored in the database — zero hard-coded role checks in UI components.

---

## Quick Start

```bash
cd frontend
npm install
npm run dev -- --host
```

- Opens on `http://localhost:5173` (accessible from phones on the same Wi-Fi/hotspot via your laptop's LAN IP).
- Production build check:

```bash
npm run build
```

---

## Environment Variables (`frontend/.env`)

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_URL` | `http://localhost:8000` | FastAPI backend base URL (no trailing slash) |
| `VITE_USE_MOCK` | `true` | `true` runs built-in stateful mock fixtures in `src/api/mock.js`; `false` calls the real backend |
| `VITE_SHOW_DEV_PICKER` | `true` | Shows the one-click seeded account switcher on the login screen (dev/demo only) |

To switch to the real backend: set `VITE_USE_MOCK=false` and `VITE_API_URL=http://<backend-host>:8000` in `.env`, then restart Vite.

---

## Demo / Seeded Accounts (Mock Mode)

Password for all seeded accounts: **`password`**

| Role | Name | Phone | Village | Default Language | Landing Screen |
|---|---|---|---|---|---|
| Admin | Rajesh Tiwari | `9826000001` | Depalpur | EN | `/dashboard` |
| Owner | Virendra Chouhan | `9826000002` | Indore | EN | `/dashboard` |
| Staff | Pooja Verma | `9826000003` | Hatod | EN | `/callbacks` |
| Operator | Rameshwar Patidar | `9826000004` | Gautampura | HI | `/jobs` |
| Farmer | Devendra Patidar | `9826011001` | Depalpur | HI | `/bookings` |
| Farmer | Sunita Bai | `9826011002` | Sanwer | HI | `/bookings` |

---

## What Is Built (Phases 1–3)

### Phase 1 — Foundation
- **Single login screen** (`src/pages/login/LoginPage.jsx`): Phone + password login for all 5 roles + dev quick-picker.
- **Dynamic DB-driven shell** (`src/layout/`): Sidebar built strictly from modules where `can_read === true`; `RouteGuard` redirects blocked URLs to the user's landing page.
- **Shared reusable components** (`src/components/shared/`): `DataTable`, `FormDialog`, `StatusBadge`, `ActionGuard`.
- **Error & state handling**:
  - `401` → clears JWT, redirects to `/login`
  - `403` → shows toast with backend message and refreshes `/api/me`
  - `404` → renders `NotFoundState` (used when rows are outside `"own"` scope)
  - `409` → renders `ConflictBanner` with one-click **Use next free slot** button
  - Network failure → Retry card
- **EN / HI toggle** (`src/i18n/`) and **Light / Dark theme toggle**.
- **UTC → IST display** (`src/lib/format.js`): all backend timestamps display in `Asia/Kolkata`.
- `localStorage` stores **only** JWT, language, and theme preference.

### Phase 2 — Farmer Screens (`src/pages/farmer/`)
- **My Fields** (`/fields`): add/edit/delete saved fields in bigha or acres (backend converts and saves in acres).
- **Book a Machine** (`/bookings/new`): machine type, saved field, crop, date, live API free slots (paired tractor + operator), `409` conflict handling with next free slot. Also serves Staff with `?farmer_id=...&phone=...&callback_id=...`.
- **My Bookings** (`/bookings`) & **Detail** (`/bookings/:id`): shared across roles (mobile cards for `"own"` scope with queue # and 4-digit job code; `DataTable` for `"all"` scope), reschedule/cancel dialogs, `404` on another farmer's booking ID.
- **Notifications** (`/notifications`): Hindi + English feed, live 8s polling, interactive **Keep / Reschedule / Cancel** buttons on rain/repair/conflict alerts, **Book Straw Reaper** shortcut, and **View My Bills** link.
- **My Bills & Khata** (`/bills`): read-only summary cards and itemised bills directly from backend totals (GST always ₹0).

### Phase 3 — Staff / Call Desk Screens (`src/pages/staff/`)
- **Callbacks** (`/callbacks`): quick missed-call form, open list oldest first (8s polling), **Book Now** (auto-closes callback on booking save), **No Booking Needed**, and **Not Reachable** (increments `tries`).
- **Farmers** (`/farmers`): searchable directory, 30-second quick-create (with optional first field), one-click **Book Now**.
- **Schedule Board & Rain Alert** (`/schedule`): one row per machine with paired tractor badges, fair queue list in request order, **Rain Alert** sender (villages + date), and reply tracking.
- **Send Messages** (`/send-messages`): targeted Hindi + English in-app notifications & SMS messages (`sms_messages`) for individual farmer, village, or affected booking with editable templates and live preview.
- **Machines & Operators** (`/machines`): fleet status cards, yellow service-due warnings, **Mark Serviced**, **Log Repair**, **Mark Repair Done**, and operator leave toggles.
- **Small Tools Counter** (`/tools`): check-out (₹1,000 deposit), late-day flags, check-in with condition + damage fee, and API settlement banner (rent, late fee, damage, refund, extra to khata).
- **Billing Desk & Payments** (`/payments`): unpaid/partly paid bills, record cash/UPI part or full payments, **Print**, **Send Reminders**, and recent payments list.

### Phase 4 — Operator Phone Screens (`src/pages/operator/`)
- **My Day Plan** (`/jobs`): Hindi-first, 8s polling, 48px–56px touch targets, no prices exposed.
- **Job Screen** (`/jobs/:id`): `START` (meter) → `PAUSE` (stuck / breakdown) → `RESUME` → `END` (end meter, acres, stuck minutes, rear camera photo, farmer's 4-digit job code). Auto-generates bill on completion and enforces `404` on other operators' jobs.
- **Add Diesel** (`/diesel`): log litres & cost against a machine.
- **Report Breakdown** (`/repairs`): immediately marks machine `in_repair` and logs repair entry.

### Phase 5 — Owner & Admin Screens (`src/pages/owner/`, `src/pages/admin/`)
- **Owner Dashboard** (`/dashboard`): `Today` / `This Week` / `This Season` tabs, P&L KPIs, **Recharts** bar chart, per-machine table (idle machines highlighted), dues oldest first, operator pay, tools summary, **Export CSV**, and **Print**.
- **Finances** (`/finances`): loan EMIs and **40% harvester subsidy claim** status.
- **Admin Users** (`/admin/users`): list, add, activate/deactivate users & assign roles.
- **Roles & Permissions Grid** (`/admin/permissions`): live role × module C/R/U/D checkbox grid + `all`/`own` scope dropdown with Admin self-lockout protection.
- **Audit & SMS Logs Viewer** (`/admin/logs`): System Status strip + **SMS Log (`sms_messages`)**, **In-App Notifications** (detail modal), and **Audit Logs** (handles JSON object `details`).

### Phase 6 — Polish & Demo Readiness
- Vite `manualChunks` code-splitting (`vendor`, `charts`, `icons`) for clean builds with zero chunk warnings.
- Full 5-minute click-by-click demo script in [DEMO_SCRIPT.md](./DEMO_SCRIPT.md).
- Schema alignment notes verified against Member 1's `origin/backendm1` `models.py`.

---

## Project Structure

```text
frontend/
  src/
    api/          # client.js (JWT + mock toggle), config.js (paths), auth.js, farmer.js, staff.js, mock.js
    components/
      feedback/   # ApiErrorBridge, ErrorState (404/409/network), LoadingSkeleton
      shared/     # DataTable, FormDialog, StatusBadge, ActionGuard
      ui/         # Button, Input, Card, Badge, Skeleton (shadcn-style JSX)
      RouteGuard.jsx
    hooks/        # useMe, usePermissions, useApiQuery, useTheme, useToast
    i18n/         # index.jsx, en.json, hi.json
    layout/       # AppLayout, Sidebar, Topbar, moduleNav.js
    lib/          # format.js (IST + INR), storage.js, utils.js
    pages/
      login/
      farmer/     # FieldsPage, BookMachinePage, BookingsPage, BookingDetailPage, NotificationsPage, BillsPage
      staff/      # CallbacksPage, FarmersPage, ScheduleBoardPage, SendMessagesPage, MachinesPage, ToolsCounterPage, BillingDeskPage
```

---

## Backend Integration Guide

See [API_CONTRACT.md](./API_CONTRACT.md) for the exact endpoint paths and JSON shapes expected by every screen built so far.
