# Phase 2: Login, permissions and history

## What was built

| File | Job |
|---|---|
| `core/security.py` | Hash and check passwords, create and read login tokens |
| `core/deps.py` | `get_current_user`: who is making this request? |
| `core/rbac.py` | `allow`: may they do this? `apply_scope`: which rows may they see? |
| `core/audit.py` | `log_action`: save who changed what |
| `queries/` | All the SQL: users, permissions, audit |
| `services/auth.py` | The login rules |
| `routers/auth.py` | `POST /api/auth/login` and `GET /api/me` |
| `schemas/auth.py` | The exact shape of requests and responses |
| `tests/test_rbac.py` | Automatic checks for all of this |

## The journey of one request

A farmer opens booking 12:

1. **Token.** The browser sends `Authorization: Bearer <token>`. `decode_token` checks the
   signature and the 12-hour expiry, and gives back the user id. If it is wrong: **401**.
2. **User.** `get_current_user` reads that user from the database. Missing or switched off: **401**.
3. **Permission.** `allow("bookings", "read")` reads the farmer role's row for bookings.
   No row, or `can_read` is false: **403**.
4. **Own rows.** The scope is `own`, so `apply_scope` adds `bookings.farmer_id = %s` to the query.
   If the booking belongs to someone else, no row comes back: **404**.
5. **History.** If the request changes something, the service calls `log_action` and then commits
   once, so the change and its history line are saved together.

## How to protect a route (for Members 2 and 3)

```python
@router.get("/api/bookings/{booking_id}")
def get_booking(booking_id: int, conn=Depends(get_db),
                access=Depends(allow("bookings", "read"))):
    condition, values = apply_scope("bookings", access)
    row = conn.execute(
        f"SELECT * FROM bookings WHERE id = %s AND {condition}",
        [booking_id, *values],
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Booking not found.")
    return row
```

- In real code the SQL goes in `queries/`. It is shown together here to be short.
- The own-rows rules use full table names, so do not give the main table a nickname.
- `access.user` is a dict: use `access.user["id"]`.
- After a change, call `log_action(conn, access.user, "bookings", id, "update", {...})`, then
  `conn.commit()` once.

## Key ideas

- **Hash:** scrambled text that cannot be turned back into the password.
- **Salt:** random text mixed into each hash, so equal passwords get different hashes.
- **Token (JWT):** signed, not encrypted. Anyone can read it, but nobody can change it unnoticed.
- **RBAC:** rights belong to a role, and a user has a role.
- **Transaction:** several changes that are all saved, or all thrown away.

## Questions a judge may ask

1. **Why is the role not in the token?** It would stay the same for 12 hours. We read it from the
   database on every request, so a change works on the next click.
2. **Why 404 and not 403 for another farmer's booking?** 403 would confirm that the booking exists.
3. **You use an f-string in SQL. Is that not injection?** The f-string only adds a fixed condition
   from `OWNER_FILTERS`, which we wrote ourselves. The user's values always go through `%s`.
4. **What if you forget to write an own-rows rule?** `apply_scope` refuses with 403 and logs a
   warning. It fails closed: it shows nothing instead of everything.
5. **Why does `log_action` not commit?** If it did, the history could be saved without the change,
   or the change without the history.

## Times

The database connection uses `Asia/Kolkata`, so every time comes back in Indian time, for example
`2026-12-20T09:00:00+05:30`. In Python use `datetime.now(IST)` from `config.py`. The columns are
`TIMESTAMPTZ`, which stores an exact moment, so no saved time had to be changed.

## How to test

From the `backend` folder with `.venv` active:

    python -m pip install -r requirements.txt
    python -m pytest

The tests never commit, so they leave nothing in the database.

## Assumptions and limits

- The `notifications` module was added to the own-rows rules, because the frontend contract uses it.
- There is no limit on wrong login attempts yet.
- `users` also has `name_hi` and `preferred_lang`, added in Phase 3 for the Hindi screens.
- There are no users until the seed script (Phase 4), so a real login needs that first.
