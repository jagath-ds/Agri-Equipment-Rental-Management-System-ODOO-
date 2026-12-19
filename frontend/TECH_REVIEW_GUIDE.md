# Technical Review Prep Guide — Dharti Agri Rentals Frontend (`front-end`)

This guide explains **everything built on the `front-end` branch** in plain, beginner-friendly language — assuming you are brand new to React, Tailwind CSS, Vite, and API-driven web apps.

---

## 1. Branch Snapshot (`front-end`)

All 6 planned phases are committed and pushed cleanly:

| Commit | Phase | What was added |
|---|---|---|
| `552516e` | Phase 1 | Foundation: login, dynamic sidebar, route guard, EN/HI, dark/light, shared UI, error handling, mock API |
| `fdf14a4` | Phase 2 | Farmer screens: My Fields, Book a Machine, My Bookings, Booking Detail (`404`), Notifications, My Bills |
| `64d27ed` | Phase 3 | Staff screens: Callbacks, Farmers, Schedule Board + Rain Alert, Send Messages, Machines, Tools Counter, Billing Desk + docs |
| `884a0c5` | Phase 4 | Operator phone screens: Day Plan, Job Screen (timer/meter/photo/code), Add Diesel, Report Breakdown |
| `a6d4dfc` | Phase 5 | Owner & Admin screens: Dashboard + Recharts, Finances, Users, Live Permissions Grid, Audit & SMS Logs Viewer |
| `19f5a66` | Phase 6 | Polish: Vite code-splitting (`manualChunks`), JSON safety for `audit_logs.details`, `DEMO_SCRIPT.md` |

- **Total source files:** 62 files under `frontend/src/`
- **Build status:** `npm run build` passes with **0 errors and 0 warnings**.

---

## 2. Our Tech Stack — Explained From Zero

Think of building a web app like building a shop:

| Tool | Plain-English Meaning | What it does in our app |
|---|---|---|
| **React** (`.jsx` files) | A tool to build UI out of reusable Lego blocks called **components**. | Instead of writing 20 giant HTML pages, we write small pieces (`Button`, `Card`, `DataTable`, `BookingsPage`) and combine them. |
| **Vite** (`vite.config.js`) | The fast engine that runs and bundles our React code. | Lets us run `npm run dev -- --host` (opens instantly on laptop & phone) and `npm run build` (packages optimized files for deployment). |
| **Tailwind CSS** (`index.css`) | A way to style elements using short class names right in HTML/JSX instead of separate huge CSS files. | Example: `bg-emerald-600 text-white rounded-xl p-4` means green background, white text, rounded corners, padding. `dark:...` handles dark mode automatically. |
| **React Router** (`App.jsx`) | The traffic cop for URLs inside the app. | Clicking `/bookings`, `/callbacks`, or `/admin/permissions` switches the screen **instantly** without reloading the whole browser page. |
| **TanStack Query** (`useApiQuery.js`) | A smart assistant for fetching and refreshing data from the backend. | Handles loading spinners, errors, caching, and **auto-refresh every 8 seconds** on live screens (`bookings`, `callbacks`, `schedule`, `notifications`, `jobs`). |
| **Recharts** (`OwnerDashboardPage.jsx`) | A charting library for React. | Draws the Owner's bar chart comparing **Income vs Cost vs Profit** per machine. |
| **Lucide React** | Clean SVG icon pack. | Gives us crisp icons (`Tractor`, `PhoneCall`, `Fuel`, `Wrench`, `ShieldCheck`, etc.). |
| **i18n (EN / HI)** (`src/i18n/`) | Language dictionary files (`en.json`, `hi.json`). | Every label looks up a key like `t('bookings.title')` so flipping **English ↔ हिन्दी** translates the whole screen instantly. |
| **JWT Token** (`localStorage`) | A digital ID card given after login. | Saved in `localStorage` under `dharti_jwt`. Sent automatically on every API call so the backend knows *who* you are. |
| **Mock Mode** (`src/api/mock.js`) | A fake built-in backend for development/demo. | When `VITE_USE_MOCK=true`, the app returns realistic Indore farm data without needing the backend server running. Flipping it to `false` switches the whole app to the real FastAPI backend. |

---

## 3. The 3 Core Ideas Judges Care About

If a judge asks *"What makes your frontend architecture good?"*, mention these three points:

### Idea A: One App for All 5 Roles (No Separate Portals)
- Admin, Owner, Staff, Operator, and Farmer all use **one login page** (`/login`), **one layout** (`AppLayout.jsx`), and **one codebase**.
- Pages are even reused! For example, `BookingsPage.jsx` is shared by **both** Farmers and Staff:
  - When a user has `scope: "own"` (Farmer), it renders big mobile-friendly cards with their queue `#` and 4-digit job code.
  - When a user has `scope: "all"` (Staff/Owner/Admin), it renders a dense searchable table (`DataTable`).

### Idea B: Permissions Come From the Database (Zero Hard-Coded Roles)
- You will **not** find `if (user.role === 'farmer')` inside our UI components.
- Instead, after login, the app calls **`GET /api/me`**, which returns:
  ```json
  {
    "user": { "id": 101, "name": "Devendra Patidar", "phone": "9826011001" },
    "role": { "id": 5, "name": "farmer" },
    "permissions": [
      { "module": "bookings", "can_create": true, "can_read": true, "can_update": true, "can_delete": true, "scope": "own" }
    ]
  }
  ```
- **Sidebar (`Sidebar.jsx`)**: only shows menu items where `can_read` is `true`.
- **RouteGuard (`RouteGuard.jsx`)**: if someone manually types `/admin/permissions` without permission, it redirects them back to their own home screen.
- **ActionGuard (`ActionGuard.jsx`)**: wraps Add / Edit / Delete buttons so they hide automatically if `can_create` / `can_update` / `can_delete` is `false`.
- **Security note:** Hiding buttons is only for good UX — the backend still enforces every rule and returns **`403`** (not allowed) or **`404`** (someone else's row).

### Idea C: Backend Is the Single Source of Truth (Zero Business Math in UI)
The frontend **never calculates**:
- Double-booking overlap checks or travel gaps
- Queue numbers
- Bigha → acre conversions
- Stuck-time deductions, billing totals, or GST (`₹0`)
- Tool deposit, late fee, damage, or refund settlement
- Service-due alerts or P&L profits

The frontend **only** sends user actions to the API and displays whatever the API sends back (formatted nicely in INR and IST time).

---

## 4. How Data Flows (Step by Step)

```text
User clicks a button (e.g. "Confirm Booking")
        │
        ▼
React Page (e.g. BookMachinePage.jsx)
        │  calls helper in src/api/farmer.js
        ▼
src/api/client.js  (SINGLE doorway for all API calls)
        │  attaches JWT token ("Authorization: Bearer <token>")
        ├── If VITE_USE_MOCK=true  ──▶ src/api/mock.js (fake in-memory DB)
        └── If VITE_USE_MOCK=false ──▶ Real FastAPI Backend (http://localhost:8000)
        │
        ▼
Response comes back:
  • 200 OK   ──▶ TanStack Query updates cache & UI re-renders automatically
  • 401      ──▶ Clears JWT, shows toast, redirects to /login
  • 403      ──▶ Shows red toast & refreshes /api/me (revoked buttons vanish!)
  • 404      ──▶ Shows "Record not found" screen (protects other farmers' rows)
  • 409      ──▶ Shows conflict banner + one-click "Use next free slot" button
```

---

## 5. Simple Folder Map (`frontend/src/`)

| Folder | Role | Key Files |
|---|---|---|
| `api/` | All communication with the server | `config.js` (every endpoint URL in one place), `client.js` (fetch wrapper + JWT + error handling), `mock.js` (fake backend), `auth.js`, `farmer.js`, `staff.js`, `operator.js`, `admin.js` |
| `hooks/` | Reusable React "logic helpers" (start with `use`) | `useMe.js` (loads `/api/me`), `usePermissions.js` (`can()`, `scopeOf()`, `isAllScope()`), `useApiQuery.js` (GET wrapper with auto-refresh), `useTheme.jsx` (dark/light), `useToast.jsx` (popup alerts) |
| `components/ui/` | Small basic building blocks | `Button.jsx` (48px `lg` size for mobile), `Input.jsx`, `Card.jsx`, `Badge.jsx`, `Skeleton.jsx` |
| `components/shared/` | Smarter reusable blocks used across roles | `DataTable.jsx` (search, filter, pagination, empty state), `FormDialog.jsx` (modal popup with save lock), `StatusBadge.jsx` (consistent colors everywhere), `ActionGuard.jsx` (permission wrapper) |
| `components/feedback/` | Errors & loading states | `ApiErrorBridge.jsx` (handles 401/403 globally), `ErrorState.jsx` (404, 409 conflict banner, network retry), `LoadingSkeleton.jsx` |
| `layout/` | App frame shared by all roles | `AppLayout.jsx`, `Sidebar.jsx` (dynamic menu from `/api/me`), `Topbar.jsx`, `moduleNav.js` (maps module names to routes & icons) |
| `pages/` | One folder per role's workflows | `login/`, `farmer/`, `staff/`, `operator/`, `owner/`, `admin/`, `NotFoundPage.jsx` |
| `i18n/` | Translations | `en.json`, `hi.json`, `index.jsx` |
| `lib/` | Tiny pure helpers | `format.js` (UTC→IST time & ₹ INR display), `storage.js` (`localStorage` keys), `utils.js` (Tailwind class merger) |

---

## 6. Two React Concepts Worth Knowing for the Review

1. **Props vs State**
   - **State** (`useState`): data owned *by* a component that changes when the user clicks/types (e.g., `const [phone, setPhone] = useState('')`). When state changes, React updates the screen.
   - **Props**: data passed *into* a component from its parent (e.g., `<StatusBadge status="booked" />`).
2. **Queries vs Mutations (TanStack Query)**
   - **Query** (`useApiQuery`): for **reading** data (`GET`). Automatically handles loading, caching, and refreshing every 8 seconds.
   - **Mutation** (`useMutation`): for **changing** data (`POST`/`PATCH`/`PUT`/`DELETE`). Disables buttons while pending (`isPending`) so nobody accidentally double-clicks and books twice, then runs `invalidateQueries(...)` to refresh the lists immediately.

---

## 7. Quick Review of Every Screen Built

- **Login (`/login`)**: Phone + password for all 5 roles, standard rate card (GST ₹0), EN/HI toggle, Dark/Light toggle, and a Dev Quick Login switcher.
- **Farmer (mobile-first, Hindi default)**:
  - **My Fields (`/fields`)**: Add fields in Bigha or Acres; server converts and saves in acres.
  - **Book a Machine (`/bookings/new`)**: Pick machine type, field, crop, date, free API slot. Handles **`409`** slot conflicts with a one-click next free slot button.
  - **My Bookings (`/bookings` & `/bookings/:id`)**: Shows queue `#`, 4-digit job code, operator name, rain/repair alert banner, Reschedule/Cancel. Opening another farmer's URL (`/bookings/2`) shows **`404`**.
  - **Notifications (`/notifications`)**: Hindi + English alerts with **Keep / Reschedule / Cancel** buttons and **Book Straw Reaper** prompt.
  - **My Bills (`/bills`)**: Read-only itemised bills (stuck hours deducted, GST ₹0, deposit adjusted, total khata due).
- **Staff (Call Desk)**:
  - **Callbacks (`/callbacks`)**: Log missed calls, oldest open first, **Book Now** (auto-closes callback when booking saves), **No Booking Needed**, **Not Reachable** (`tries` counter).
  - **Farmers (`/farmers`)**: Search by phone, 30-second quick-create, **Book Now**.
  - **Schedule Board (`/schedule`)**: One row per machine with paired tractor badges (`SD-02 + TR-01`), fair queue order, **Rain Alert** sender, reply tracker.
  - **Send Messages (`/send-messages`)**: Targeted Hindi + English notification & SMS composer with editable templates and live preview.
  - **Machines (`/machines`)**: Fleet status, yellow service-due warnings, **Mark Serviced**, **Log Repair**, **Mark Done**, operator leave toggle.
  - **Tools Counter (`/tools`)**: Check-out (₹1,000 deposit), late badge, check-in with damage fee, displays API settlement (refund & extra billed to khata).
  - **Billing Desk (`/payments`)**: Record Cash/UPI part or full payments, **Print**, **Send Reminders**.
- **Operator (phone-first, Hindi default, 48px–56px buttons, no prices)**:
  - **My Day Plan (`/jobs`)**: Today's assigned jobs in order.
  - **Job Screen (`/jobs/:id`)**: `START` (meter) → live server-synced timer → `PAUSE` (stuck/breakdown) → `RESUME` → `END` (end meter, acres, stuck minutes, rear camera photo, farmer's 4-digit job code). Completing triggers auto-bill generation.
  - **Add Diesel (`/diesel`)**: Log fuel litres & cost.
  - **Report Breakdown (`/repairs`)**: Marks machine `in_repair` immediately.
- **Owner**:
  - **Dashboard (`/dashboard`)**: `Today` / `This Week` / `This Season`, **Recharts** bar chart, per-machine table (highlights **idle** machines), dues oldest first, operator pay, tools summary, **Export CSV**, **Print**.
  - **Loans & Subsidy (`/finances`)**: Loan EMIs and **40% Combine Harvester subsidy claim** status.
- **Admin**:
  - **Users (`/admin/users`)**: Add, deactivate, assign roles.
  - **Roles & Permissions Grid (`/admin/permissions`)**: Live role × module C/R/U/D checkbox grid + `all`/`own` scope dropdown (prevents admin self-lockout).
  - **Audit & SMS Logs (`/admin/logs`)**: System status strip + **SMS Log (`sms_messages`)**, **In-App Notifications** (detail modal), and **Audit Logs**.

---

## 8. Likely Technical Review Questions & Simple Answers

**Q1: Why did you build it with React + Vite + Tailwind instead of plain HTML/CSS/JS?**  
> Because we have 5 roles and 18+ interactive screens. React lets us reuse components like `DataTable`, `FormDialog`, and `StatusBadge`, Vite gives us instant dev reloads and small split bundles, and Tailwind lets us style responsive mobile + desktop screens fast with built-in dark mode.

**Q2: What happens if a farmer tries to open another farmer's booking URL?**  
> The API filters by `scope: "own"` and returns `404`. Our `BookingDetailPage` catches `404` and displays a clean `NotFoundState` page — never leaking another farmer's data.

**Q3: How do you prove RBAC isn't hard-coded?**  
> Every menu link (`Sidebar.jsx`), route (`RouteGuard.jsx`), and button (`ActionGuard.jsx`) reads the live `permissions` array returned by `GET /api/me`. When Admin unticks a checkbox in `/admin/permissions`, the change saves and the button disappears immediately on refresh/refetch.

**Q4: How do you handle two farmers booking the same tractor slot at once?**  
> The backend handles the locking and returns HTTP `409` with a `suggested_slot`. Our UI catches `409` and renders `ConflictBanner` with a one-click **Use next free slot** button.

**Q5: How do you switch from Mock Mode to the real FastAPI backend?**  
> Change just two lines in `frontend/.env` (`VITE_USE_MOCK=false` and `VITE_API_URL=http://localhost:8000`). Every API path lives in one file: `src/api/config.js`.

**Q6: Why didn't you store bookings or bills in `localStorage`?**  
> Because `localStorage` is only per-browser and would go stale across phones and users. We store only the JWT token, language, and theme in `localStorage` — all real data comes from the API via TanStack Query.

**Q7: How are timestamps handled for India?**  
> The backend stores and sends UTC timestamps. Our `formatIST()` helper in `src/lib/format.js` converts every timestamp to `Asia/Kolkata` (IST) when displaying it.

**Q8: Did you verify compatibility with Member 1's backend models (`backendm1`)?**  
> Yes! All 19 tables align closely. Only 3 tiny things to match once M1 pushes Phase 2 API routes: `Callback.status` (`"done"` vs `"closed"`), `AuditLog.details` (already handled safely as JSON or string in `LogsViewerPage.jsx`), and `Finance.interest_part`.

**Q9: Why does your production build have multiple JS files (`vendor`, `charts`, `icons`, `index`)?**  
> We configured `manualChunks` in `vite.config.js` (code splitting). It separates heavy libraries like Recharts from our core app code so Vite builds cleanly with zero chunk warnings and faster browser caching.

**Q10: How did you make the Operator and Farmer screens easy to use on a phone?**  
> Mobile-first stacked cards, Hindi as the default language with an EN toggle, large **48px–56px touch buttons** (`size="lg"` / `h-14`), rear-camera photo picker (`capture="environment"`), and minimal typing.

---

## 9. How to Run the Demo Locally

```powershell
cd C:\Users\amalk\.gemini\antigravity\scratch\Agri-Equipment-Rental-Management-System-ODOO-\frontend
npm run dev -- --host
```

Open **`http://localhost:5173/`** on desktop (or the printed `Network:` URL on your phone).  
Follow [DEMO_SCRIPT.md](./DEMO_SCRIPT.md) for the exact 5-minute click-by-click flow.
