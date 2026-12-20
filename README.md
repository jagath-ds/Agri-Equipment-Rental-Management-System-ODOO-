# Dharti Agri Rentals

A full-stack farm machinery rental management platform built for the **Odoo x Makeaton** hackathon. It replaces paper registers and ad-hoc phone scheduling for a rural machinery rental business near Indore with one bilingual (**English / Hindi**) web app covering bookings, conflict-free scheduling, field job execution, automatic billing, payments, small-tool rentals, repairs, diesel logs, SMS helpline commands, and owner P&L reporting.

All backend timestamps are stored in UTC and displayed in **IST (`Asia/Kolkata`)**.

---

## Table of Contents

- [Pricing & Business Rules](#pricing--business-rules)
- [Roles & Features](#roles--features)
- [SMS Helpline Commands](#sms-helpline-commands)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Database Schema](#database-schema)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)
- [Demo Accounts](#demo-accounts)
- [Running Tests & Build](#running-tests--build)
- [Optional Real SMS Setup](#optional-real-sms-setup)
- [Additional Documentation](#additional-documentation)
- [Scope & Future Enhancements](#scope--future-enhancements)

---

## Pricing & Business Rules

Default rates seeded from `backend/seed_data.py` and `backend/rules/tool_rentals.py`:

| Equipment | Unit | Rate | Needs Tractor | Service Interval |
|---|---|---:|---|---|
| Tractor + Rotavator | `hour` | ₹1,000 | No | 250 hrs |
| Seed Drill | `acre` | ₹900 | Yes | 200 hrs |
| Combine Harvester | `acre` | ₹2,000 | No | 200 hrs |
| Straw Reaper | `acre` | ₹800 | Yes | 200 hrs |
| Sprayer (small tool) | `day` | ₹300 | No | — |
| Water Pump (small tool) | `day` | ₹300 | No | — |

- **Small-tool rentals**: ₹1,000 security deposit, ₹300/day rental rate, ₹300/day late fee, condition checks on checkout/return, damage fees, and automatic deposit settlement (refund or balance due to farmer khata).
- **GST**: Explicitly **₹0** (`backend/rules/billing.py`).
- **Stuck vs. breakdown pauses**: Engine-meter stuck time is deducted from hourly bills; unmetered breakdown pauses do not wipe out worked hours.
- **No double-booking**: Advisory transaction locks (`pg_advisory_xact_lock`) and row locks (`FOR NO KEY UPDATE`) prevent concurrent slot, payment, callback, and tool-checkout races.

---

## Roles & Features

One login screen and one React shell serve all **5 roles**. Menus, routes, and create/update/delete buttons are driven dynamically by database permissions returned by `GET /api/me` (17 modules, `all` vs. `own` scope).

| Role | Screens & Capabilities |
|---|---|
| **Farmer** | Manage saved fields (auto-converts local bigha to acres using village factor); book machines with live free-slot lookup and choose the SMS language (Hindi / English); reschedule or cancel; respond to rain/repair alerts (`Keep` / `Reschedule` / `Cancel`); track queue number & 4-digit job code; view itemised bills and khata balance. |
| **Staff / Call Desk** | Missed-call callback queue with retry tracking; 30-second farmer onboarding with SMS language and optional first field; schedule board & fair request-order queue; rain alerts by village/date; targeted bilingual in-app + SMS messages; fleet status, servicing, repairs & operator leave toggles; small-tool checkout/return counter; billing desk for cash/UPI part or full payments, print & reminders. |
| **Operator** | Hindi-first mobile-friendly Day Plan (no prices shown); Job Screen (`START` → `PAUSE` stuck/breakdown → `RESUME` → `END` with meter reading, last-meter display, acres covered, rear-camera field photo JPG/PNG/WEBP ≤10 MB, and farmer's 4-digit job code); diesel logs; breakdown reporting. |
| **Owner** | P&L dashboard (`Today` / `This Week` / `This Season`) with KPIs, Recharts bar chart, per-machine utilization (highlighting idle machines), oldest-first farmer dues, operator pay, tools summary, CSV export & print; Loans/EMIs and 40% harvester subsidy claim tracking. |
| **Admin** | User management (create/edit, role assignment, Hindi name/language, password reset, activate/deactivate); master setup for machine types, pricing, fleet, tools & villages; live role × module C/R/U/D & scope permissions grid (with admin self-lockout protection); audit, SMS, and notification log viewer with live DB health status. |

---

## SMS Helpline Commands

Farmers can interact with the rental desk over SMS via `POST /api/sms/incoming` (HMAC-SHA256 verified using `X-Timestamp` and `X-Signature` headers):

| Command | Action |
|---|---|
| `BOOK <CODE> <DD-MM>` | Books the first free slot for the farmer's most recent field. Codes: `ROTA` (Tractor + Rotavator), `SEED` (Seed Drill), `HARV` (Combine Harvester), `REAP` (Straw Reaper). |
| `STATUS` | Replies with the farmer's next upcoming booking. |
| `DUE` | Replies with the farmer's total unpaid balance. |
| `KEEP` | Keeps the booking after an open rain/repair alert. |
| `NEW` | Requests a new date and opens a staff callback. |
| `CANCEL` | Cancels the affected booking and closes the open alert. |

Every SMS goes out in the language the farmer chose (Hindi or English). The farmer picks it when signing up or booking; staff can set it when adding a farmer or booking for one. Unknown numbers get Hindi. Replies are sent only **after** the database transaction commits. Incoming messages are saved outside the command transaction so failed commands remain logged.

---

## Architecture

```mermaid
flowchart LR
    UI["React 18 + Vite 6\n(EN / HI, Tailwind v4,\nTanStack Query v5)"] -->|"/api (JWT Bearer)"| R["FastAPI Routers\n(20 modules)"]
    R --> S["Services\n(auth, transactions,\naudit, orchestration)"]
    S --> RU["Pure Domain Rules\n(billing, diesel, jobs,\nmaintenance, tools)"]
    S --> Q["Parameterized SQL\n(queries/, psycopg3)"]
    Q --> DB[("PostgreSQL\n19 tables, IST session")]
    S -->|"post-commit"| SMS["Android SMS Gateway\n(sms-gate.app)"]
    SMS -->|"HMAC webhook"| R
```

Key architectural decisions:

- **Raw parameterized SQL (no ORM / no Alembic)**: `schema.sql` is the single source of truth for tables and indexes; every SQL query lives in `backend/queries/` using `%s` placeholders.
- **Layered backend**: Requests flow strictly `routers/` → `services/` → `queries/` → PostgreSQL, with persistence-free business math isolated in `rules/` and shared auth/RBAC/audit/error handling in `core/`.
- **Transactional safety**: Connections run with `autocommit=True` and explicit `with conn.transaction():` blocks per unit of work. Outgoing SMS calls run strictly after commit so users are never notified about rolled-back state.
- **DB-driven RBAC**: Every route checks `allow(module, action)` and applies `all`/`own` row scoping from PostgreSQL (`roles` and `permissions` tables) across 17 modules.
- **Permission-driven UI**: The frontend reads `GET /api/me`, hides unauthorized nav items and buttons via `ActionGuard` and `RouteGuard`, handles `401`/`403`/`404`/`409` consistently, and stores only the JWT, language, and theme in `localStorage`.

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python, FastAPI `0.168.3`, Uvicorn `0.58.0`, Pydantic `2.14.4`, `pydantic-settings 2.16.4`, `psycopg[binary,pool] 3.3.10`, `bcrypt 5.0.0`, `PyJWT 2.15.1`, `httpx2 2.18.1` |
| **Database** | PostgreSQL (e.g. 16+ / 18) with raw SQL (`schema.sql`), `JSONB` audit details, partial unique indexes, and advisory locks |
| **Frontend** | React `18.3.1`, Vite `6.1.0`, Tailwind CSS `4.0.6`, React Router DOM `7.18.8`, TanStack Query `5.66.0`, Recharts `3.11.3`, Lucide React `0.475.0` |
| **Testing** | `pytest 9.2.0` (unit rules, API/RBAC integration, regressions, and multi-connection concurrency tests) |
| **Integrations** | SMS Gateway for Android (`sms-gate.app`) cloud API & HMAC-SHA256 webhooks |

---

## Database Schema

`backend/schema.sql` defines **19 tables**:

- **Access & Masters**: `roles`, `permissions`, `villages`, `users`, `fields`, `machine_types`, `machines`
- **Operations**: `bookings`, `job_logs`, `diesel_entries`, `repairs`, `tool_rentals`
- **Billing & Finance**: `bills`, `payments`, `finances`
- **Communications & Auditing**: `callbacks`, `sms_messages`, `notifications`, `audit_logs`

`tool_rentals` enforces a partial unique index (`one_open_rental_per_tool`) preventing double checkout of the same tool.

---

## Repository Structure

```text
.
├── backend/
│   ├── core/            # audit, deps, errors, rbac, security (bcrypt/JWT/HMAC)
│   ├── queries/         # parameterized SQL only (%s placeholders)
│   ├── routers/         # 20 FastAPI routers (/api/*)
│   ├── rules/           # pure calculations: billing, diesel, jobs, maintenance, tools
│   ├── schemas/         # Pydantic request/response models
│   ├── services/        # business workflows, transactions, photos, SMS, CSV export
│   ├── tests/           # pytest suites (rules, roles/RBAC, screens, regressions, concurrency)
│   ├── config.py        # pydantic-settings configuration
│   ├── database.py      # psycopg3 connection pool & schema loader
│   ├── main.py          # FastAPI app, CORS, exception handlers, router registration
│   ├── requirements.txt
│   ├── schema.sql       # PostgreSQL schema (19 tables + indexes)
│   ├── seed.py          # drops/recreates tables and loads demo data
│   ├── seed_data.py     # seeded users, villages, fleet, jobs, repairs, loans & subsidy
│   ├── seed_history.py  # generates a year of extra farmers, jobs, bills, rentals and messages
│   ├── seed_history_data.py # how much to generate, crop seasons, names and texts
│   ├── seed_tools.py    # small date and money helpers for the seed scripts
│   ├── .env.example
│   └── README.md
├── frontend/
│   ├── src/
│   │   ├── api/         # client, config, auth, farmer, staff, operator, admin, demoUsers
│   │   ├── components/  # feedback, shared (DataTable/FormDialog/ActionGuard), ui, RouteGuard
│   │   ├── hooks/       # useMe, usePermissions, useApiQuery, useTheme, useTimeCheck, useToast
│   │   ├── i18n/        # en.json, hi.json, provider
│   │   ├── layout/      # AppLayout, Sidebar, Topbar, moduleNav
│   │   ├── lib/         # format (IST + INR), names (HI maps), storage, utils
│   │   └── pages/       # login, farmer, staff, operator, owner, admin
│   ├── package.json
│   ├── vite.config.js   # /api proxy, host:true LAN access, manualChunks
│   ├── .env.example
│   ├── API_CONTRACT.md
│   ├── DEMO_SCRIPT.md
│   └── README.md
├── docs/
│   ├── operations-api-contract.md
│   └── sql-architecture.md
├── .gitignore
└── README.md
```

---

## Getting Started

### Prerequisites

- **Python 3.11+**
- **Node.js 18+** and `npm`
- **PostgreSQL** (running locally; default port `5432`)

### 1. Create the database

In Windows Command Prompt or PowerShell (adjust the PostgreSQL path/version as needed):

```powershell
createdb -U postgres dharti
```

(Or on Windows with PostgreSQL 18 default path: `& "C:\Program Files\PostgreSQL\18\bin\createdb.exe" -U postgres dharti`.)

### 2. Backend setup & run

**PowerShell:**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Generate a `JWT_SECRET`:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Edit `backend\.env` with your PostgreSQL password (`DATABASE_URL`) and generated `JWT_SECRET`.

Seed demo data and start FastAPI:

```powershell
python seed.py
python -m uvicorn main:app --reload
```

> **Warning:** `python seed.py` **drops and recreates all tables** with demo data. Skip it when you want to keep existing data.

API base URL: `http://127.0.0.1:8000`
Interactive Swagger docs: `http://127.0.0.1:8000/docs`

### 3. Frontend setup & run

Open a second terminal:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://localhost:5173`.
To test on a phone connected to the same Wi-Fi, open the `Network` URL printed by Vite (Vite proxies `/api` to `http://127.0.0.1:8000` automatically when `VITE_API_URL` is left empty).

*(On macOS/Linux, activate the venv with `source .venv/bin/activate` and copy env files with `cp .env.example .env`.)*

---

## Environment Variables

### Backend (`backend/.env`, copied from `backend/.env.example`)

| Variable | Required | Description |
|---|---|---|
| `DATABASE_URL` | Yes | PostgreSQL connection URL (`postgresql://USER:PASSWORD@HOST:PORT/DATABASE`). |
| `JWT_SECRET` | Yes | Secret key used to sign HS256 JWT tokens (12-hour expiry). |
| `FRONTEND_URL` | No | Allowed CORS origin (default: `http://localhost:5173`). |
| `SMS_GATEWAY_URL` | No | SMS Gateway for Android cloud endpoint (`https://api.sms-gate.app/3rdparty/v1/messages`). |
| `SMS_GATEWAY_USER` | No | Gateway basic-auth username from the Android app. |
| `SMS_GATEWAY_PASSWORD` | No | Gateway basic-auth password from the Android app. |
| `SMS_WEBHOOK_KEY` | No | Webhook HMAC-SHA256 signing key from the Android app. |
| `SMS_ONLY_TO` | No | Comma-separated 10-digit allowlist (or `*` for all numbers). |
| `TEST_DATABASE_URL` | No | Separate test DB URL (must contain `test` in its name) for `test_two_at_once.py`. |

### Frontend (`frontend/.env`, copied from `frontend/.env.example`)

| Variable | Required | Description |
|---|---|---|
| `VITE_API_URL` | No | Leave empty to use Vite's `/api` proxy (recommended for local & LAN testing). |
| `API_PROXY_TARGET` | No | Override target for Vite's `/api` proxy (default: `http://127.0.0.1:8000`). |
| `VITE_SHOW_DEV_PICKER` | No | Set `true` to show one-click demo logins during `npm run dev` (`false` hides it). |

---

## Demo Accounts

Seeded password for all accounts: **`password`**

| Role | Name | Phone | Village | Default Language |
|---|---|---|---|---|
| Admin | Rajesh Tiwari | `9826000001` | Depalpur | EN |
| Owner | Virendra Chouhan | `9826000002` | Rau | EN |
| Staff | Pooja Verma | `9826000003` | Hatod | EN |
| Operator | Rameshwar Patidar | `9826000004` | Gautampura | HI |
| Farmer | Devendra Patidar | `9826011001` | Depalpur | HI |
| Farmer | Sunita Bai | `9826011002` | Sanwer | HI |

Seed data includes 40 villages across Indore/Dewas/Dhar, 5 roles, 4 office staff, 10 operators, 150 farmers (about a quarter choose English SMS), 8 tractors, 5 seed drills, 2 combine harvesters, 2 straw reapers, 6 sprayers, 4 water pumps, 400 finished jobs over the past year that follow the crop seasons (with job logs, diesel, bills and payments), 3 jobs for today, 15 upcoming bookings, 63 tool rentals (1 overdue), 30 repairs, 2 tractor loans with a year of EMIs, a 40% harvester subsidy claim, and realistic callbacks, notifications, SMS and audit logs.

---

## Running Tests & Build

### Backend tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

Most tests run inside rolled-back transactions, leaving your database untouched.

### Concurrency tests (`test_two_at_once.py`)

Create a separate database whose name includes `test`, set `TEST_DATABASE_URL`, and run:

```powershell
createdb -U postgres dharti_test
$env:TEST_DATABASE_URL = "postgresql://postgres:YOUR_PASSWORD@localhost:5432/dharti_test"
.\.venv\Scripts\python.exe -m pytest tests\test_two_at_once.py -q
```

### Frontend production build

```powershell
cd frontend
npm run build
```

---

## Optional Real SMS Setup

1. Install **SMS Gateway for Android** (`sms-gate.app`) on a helpline phone and enable **Cloud server**.
2. Populate `SMS_GATEWAY_URL`, `SMS_GATEWAY_USER`, `SMS_GATEWAY_PASSWORD`, `SMS_WEBHOOK_KEY`, and `SMS_ONLY_TO` in `backend/.env`.
3. Expose port `8000` over HTTPS (for example, `ngrok http 8000`) and register the `sms:received` webhook pointing to `https://<your-host>/api/sms/incoming`.

Full step-by-step instructions and the `curl` webhook registration command are in [backend/README.md](backend/README.md).

> **Safety:** Always restrict `SMS_ONLY_TO` during demos — the seeded phone numbers are synthetic and may belong to real people.

---

## Additional Documentation

- [backend/README.md](backend/README.md) — Backend architecture notes & SMS webhook setup
- [frontend/README.md](frontend/README.md) — Frontend modules, components & UX notes
- [frontend/DEMO_SCRIPT.md](frontend/DEMO_SCRIPT.md) — Guided end-to-end demo walkthrough
- [frontend/API_CONTRACT.md](frontend/API_CONTRACT.md) — Frontend API contract reference
- [docs/operations-api-contract.md](docs/operations-api-contract.md) — Jobs, billing, repairs, tools & diesel API contract
- [docs/sql-architecture.md](docs/sql-architecture.md) — SQL design & locking architecture notes

---

## Scope & Future Enhancements

Items intentionally left outside the current release:

- Spare parts inventory management
- Bulk village-head booking workflows
- Admin bill-correction workflow
- WhatsApp message ingestion alongside SMS
