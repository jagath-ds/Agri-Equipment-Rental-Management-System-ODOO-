# How the frontend talks to the backend

All paths are in `src/api/config.js`. The full list, with every field, is at http://127.0.0.1:8000/docs.
Rules for jobs, bills, repairs and tools are in `docs/operations-api-contract.md`.

- Times are Indian time (`+05:30`). Amounts are numbers.
- The browser calls `/api/...` on its own address and Vite passes it on to the backend, so phones work too.
- The backend decides everything: permissions, free slots, acres, bills, refunds.

## Errors

Every error is `{"detail": "a message people can read"}`.

| Status | What the app does |
|---|---|
| 401 | Forgets the login and opens the login page |
| 403 | Shows the message and loads the permissions again, so removed buttons disappear |
| 404 | Shows "not found". Also used for another person's record |
| 409 on a booking | Shows the message and a button for `next_free_slot: {start_at, end_at}` |

## Calls by screen

| Screen | Calls |
|---|---|
| Login | `POST /auth/login`, `GET /me` |
| Fields | `GET, POST /fields`, `PATCH, DELETE /fields/{id}` with `{name, village_id, size, unit: "bigha" or "acre", farmer_id?}` |
| Book a machine | `GET /availability?machine_type_id=&field_id=&date=&booking_id=` for the `free` times of a day, `GET /availability/check?...&start_at=&end_at=` for one chosen time (06:00 to 19:30, at least 30 minutes), `POST /bookings` with `{machine_type_id, field_id, crop, start_at, end_at, farmer_id?, callback_id?, preferred_lang?}`. `preferred_lang` (`hi` or `en`) is saved on the farmer and decides the language of every SMS |
| Bookings | `GET /bookings`, `GET /bookings/{id}`, `GET /bookings/{id}/photo`, `PATCH /bookings/{id}/reschedule`, `PATCH /bookings/{id}/move` (staff), `PATCH /bookings/{id}/cancel` |
| Notifications | `GET /notifications?mine=true`, `PATCH /notifications/{id}/read`, `PATCH /notifications/{id}/respond` with `{response: "keep", "reschedule" or "cancel"}` |
| Callbacks | `GET /callbacks?status=open or done`, `POST /callbacks`, `PATCH /callbacks/{id}` with `{action: "no_booking" or "not_reachable"}` |
| Farmers | `GET /farmers`, `POST /farmers` (`preferred_lang` is `hi` unless sent). The answer has a `pin` that is shown only once |
| Schedule board | `GET /machines`, `GET /bookings`, `POST /alerts/rain` with `{date, village_ids}`, `GET /alerts/rain/status?date=` |
| Send messages | `POST /messages/send` with `{target_type, farmer_id, village_id or booking_id, type, text_hi, text_en}` |
| Machines | `PATCH /machines/{id}`, `GET /users/operators`, `PATCH /users/{id}/leave`, `POST /repairs`, `POST /repairs/{id}/done` |
| Tools | `GET /tools`, `POST /tools/checkout`, `POST /tools/rentals/{id}/checkin` |
| Billing desk | `GET /bills`, `GET, POST /payments`, `POST /bills/remind` (no body: everyone who owes money) |
| Jobs | `GET /jobs`, `POST /jobs/{id}/start`, `pause`, `resume`, `photo` (the image itself as the body) and `end` |
| Diesel | `GET, POST /diesel`. `booking_id` is added when the machine is in a running job |
| Dashboard | `GET /reports?period=today, week or season`, `GET /reports/dues/villages` |
| Loans | `GET /finances`, `PATCH /finances/{id}` |
| Admin | `/users`, `/permissions`, `/machine-types`, `/machines`, `/villages`, `/audit-logs`, `/sms-messages`, `/system/status` |
