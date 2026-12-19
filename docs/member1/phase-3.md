# Phase 3: Admin APIs

## What was built

| Route | What it does | Who may use it |
|---|---|---|
| `GET /api/users` | List, with `?search=` and `?role=` | users: read |
| `POST /api/users` | Add a user | users: create, or farmers: create (farmers only) |
| `PATCH /api/users/{id}` | Edit, activate or deactivate | users: update |
| `POST /api/users/{id}/reset-password` | Set a new password | users: update |
| `GET /api/permissions` | The full grid: 5 roles x 17 modules | permissions: read |
| `PUT /api/permissions/{role}` | Save one role's rows | permissions: update |
| `GET /api/villages`, `/api/machine-types` | Lists for dropdowns | anyone logged in |
| `POST`, `PATCH` on those two | Add or edit, including the rate | machines: create |
| `GET /api/machines` | List, with a service warning | machines: read |
| `PATCH /api/machines/{id}` | Status, or mark serviced | machines: update |
| `POST /api/machines`, and editing its code or hours | Set up a machine | machines: create |
| `DELETE` on villages, types, machines | Only if nothing uses it | machines: delete |
| `GET /api/audit-logs` | Filter by user, module, dates | logs: read |
| `GET /api/sms-messages` | Filter by direction, status, phone | logs: read |
| `GET /api/system/status` | Database check, counts, last 10 failed SMS | logs: read |

## Key ideas

- **Errors:** a service raises `NotFound`, `BadRequest`, `Forbidden` or `Conflict`. `main.py` turns
  each into 404, 400, 403 or 409. So services never deal with HTTP.
- **`allow_all`:** like `allow`, but the scope must also be `all`. Admin lists have no "own rows".
- **Deactivate, never delete, a user:** old bookings and bills still need to show their name.
- **Lockout guard:** admin must keep read and update on `permissions` and `users`. Otherwise nobody
  could log in and undo the mistake. Admins also cannot deactivate themselves or change their own role.
- **All or nothing:** one wrong row in the grid means none of the rows are saved.
- **`queries/common.py`:** builds INSERT and UPDATE from a dict. Values go through `%s`. Column names
  cannot use `%s`, so they go through `sql.Identifier`, which quotes them safely. The names come
  from our own schemas, never from the user.

## Questions a judge may ask

1. **You change a rate. What happens to old bookings?** Nothing. The rate was copied into the booking
   when it was made. There is a test for this.
2. **How do you prove who changed a permission?** Every changed row is in the audit log with the old
   and new value.
3. **Two admins add the same phone number at the same moment?** The database has a UNIQUE rule, so the
   second one fails and gets a clear 409 message. Checking first in Python could miss this.
4. **Can a village be deleted while farmers live there?** No. The foreign key stops it: 409.
5. **Can staff change prices?** No. Staff have `update` on machines for the status only. Prices and
   setup need `create`, which only admin has.

## How to test

    python -m pytest

The tests replace `commit()` with a counter and undo everything at the end, so they leave nothing in
the database. They also check that every change commits exactly once.

## Assumptions

- There is no separate module for villages and prices, so they use the `machines` permission.
- The frontend saves one role at a time, so the route is `PUT /api/permissions/{role}`.
- "Bookings today" counts bookings that start today and are not cancelled.
- The service warning starts 10 engine hours before the service is due.
