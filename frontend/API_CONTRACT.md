# Frontend ↔ Backend API Contract (v4)

All endpoint paths are centralized in `src/api/config.js`.
All timestamps returned by the backend must be **UTC ISO-8601 strings** (e.g. `2026-12-20T03:30:00Z`). The frontend displays them in **IST (`Asia/Kolkata`)**.

All business logic (overlap locking, travel gap, queue order, bigha→acre conversion, billing, stuck time, deposit/late/damage math, service-due flags, and permissions) runs strictly on the backend.

---

## 1. Error Response Shape

Non-2xx responses should return JSON with `detail` or `message`:

```json
{
  "detail": "Plain human-readable error message",
  "message": "Plain human-readable error message"
}
```

### Status Codes Handled Globally
- **`401`**: Clears JWT, shows toast, redirects to `/login`.
- **`403`**: Shows toast with message and invalidates `GET /api/me` so revoked controls disappear.
- **`404`**: Renders `NotFoundState` (used both for missing IDs and rows outside `"own"` scope).
- **`409`**: Renders `ConflictBanner` with one-click next free slot button when `suggested_slot` is included:

```json
{
  "detail": "This slot was just booked by another farmer.",
  "suggested_slot": {
    "slot_id": "2026-12-20-2-13",
    "start_at": "2026-12-20T07:30:00Z",
    "end_at": "2026-12-20T09:30:00Z",
    "machine_code": "SD-02",
    "tractor_code": "TR-05",
    "operator_name": "Harish Meena",
    "operator_name_hi": "हरीश मीना"
  }
}
```

---

## 2. Auth & Session

### `POST /api/auth/login`
Request: `{ "phone": "9826011001", "password": "password" }`
Response:
```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "user": { "id": 101, "name": "Devendra Patidar", "phone": "9826011001" },
  "role": { "id": 5, "name": "farmer" }
}
```

### `GET /api/me`
Response:
```json
{
  "user": {
    "id": 101,
    "name": "Devendra Patidar",
    "name_hi": "देवेंद्र पाटीदार",
    "phone": "9826011001",
    "village": "Depalpur",
    "preferred_lang": "hi",
    "is_active": true
  },
  "role": { "id": 5, "name": "farmer" },
  "permissions": [
    {
      "module": "bookings",
      "can_create": true,
      "can_read": true,
      "can_update": true,
      "can_delete": true,
      "scope": "own"
    }
  ]
}
```

Supported modules: `bookings`, `fields`, `farmers`, `callbacks`, `machines`, `tools`, `jobs`, `diesel`, `repairs`, `bills`, `payments`, `notifications`, `finances`, `reports`, `users`, `permissions`, `logs`.

### `GET /api/auth/dev-users` *(dev only)*
Returns seeded accounts for the login quick-picker (`id`, `name`, `name_hi`, `phone`, `village`, `role`, `preferred_lang`).

---

## 3. Reference Lookups

- `GET /api/villages` → `[{ id, name, name_hi, district, bigha_to_acre }]`
- `GET /api/machine-types` → `[{ id, code, name, name_hi, unit, rate, needs_tractor }]`

---

## 4. Fields & Bookings

- `GET /api/fields` (scoped by permissions) → `[{ id, farmer_id, village_id, village_name, village_name_hi, name, acres, updated_at }]`
- `POST /api/fields` → `{ name, village_id, input_unit: "bigha" | "acre", input_value }` (backend converts to `acres`)
- `PATCH /api/fields/{id}`
- `DELETE /api/fields/{id}`

- `GET /api/bookings/slots?machine_type_id=&field_id=&date=` → `[{ slot_id, start_at, end_at, machine_code, tractor_code, operator_name, operator_name_hi, travel_gap_min, available }]`
- `GET /api/bookings` (scoped: `"own"` for farmer, `"all"` for staff/owner/admin)
- `GET /api/bookings/{id}` (returns `404` if outside `"own"` scope)
- `POST /api/bookings` → `{ machine_type_id, field_id, crop, start_at, end_at, farmer_id?, callback_id? }`
  - If `callback_id` is passed, backend auto-closes that callback.
  - Returns `409` with `suggested_slot` if slot overlaps.
- `POST /api/bookings/{id}/reschedule` → `{ start_at, end_at }` (returns `409` on overlap)
- `POST /api/bookings/{id}/cancel`

---

## 5. Notifications & Messaging (v4)

- `GET /api/notifications` (scoped) → `[{ id, user_id, booking_id, type, text_hi, text_en, response, is_read, created_at }]`
- `POST /api/notifications/{id}/read`
- `POST /api/notifications/{id}/respond` → `{ response: "keep" | "reschedule" | "cancel" }`
- `POST /api/messages/send` → `{ target_type: "farmer" | "village" | "booking", farmer_id?, village_id?, booking_id?, type, text_hi, text_en }`
  - Creates both `notifications` and `sms_messages` entries (dispatched via Android SMS Gateway).
- `POST /api/alerts/rain` → `{ date, village_names: ["Depalpur", ...] }`
- `GET /api/sms-messages` → `[{ id, direction: "in" | "out", phone, user_name, text, status: "sent" | "failed" | "received", created_at }]`

---

## 6. Staff / Desk Operations

### Callbacks (v4 workflow)
- `GET /api/callbacks?status=open|closed|all` (open list sorted oldest first)
- `POST /api/callbacks` → `{ phone, note }`
- `POST /api/callbacks/{id}/close` (no booking needed)
- `POST /api/callbacks/{id}/not_reachable` (increments `tries`, stays open)

### Farmers
- `GET /api/farmers?q=`
- `POST /api/farmers` → `{ name, phone, village_id, field_name?, input_unit?, input_value? }`

### Machines, Operators & Repairs
- `GET /api/machines` → `[{ id, code, type_id, type_name, type_name_hi, status, engine_hours, service_due_at_hours, service_warning, is_tool }]`
- `PATCH /api/machines/{id}` → `{ status?, mark_serviced? }`
- `GET /api/users/operators` → `[{ id, name, name_hi, phone, village_name, hourly_wage, on_leave }]`
- `PATCH /api/users/{id}/leave` → `{ on_leave: true | false }`
- `GET /api/repairs`
- `POST /api/repairs` → `{ machine_id, type: "breakdown" | "service", issue, cost }`
- `POST /api/repairs/{id}/done` → `{ cost? }`

### Small Tools Counter
- `GET /api/tools` → `{ tools: [...], rentals: [...] }`
- `POST /api/tools/checkout` → `{ machine_id, farmer_id, days_booked, condition_out }`
- `POST /api/tools/rentals/{id}/checkin` → `{ condition_in, damage_fee }`
  - Response: `{ rental, settlement: { rent, late_fee, damage_fee, deposit, refund, extra_to_khata } }`

### Bills & Payments
- `GET /api/bills` → `{ summary: { total_due, total_paid, count }, items: [...] }`
- `POST /api/bills/remind` → `{ ok: true, count }`
- `GET /api/payments`
- `POST /api/payments` → `{ bill_id, amount, mode: "cash" | "upi" }`
