# Member 3 API and integration contract

## Integration state

Member 3's router factory now accepts Member 1's actual `get_db`, `allow(module, action)`, and `core.audit.log_action` functions, plus Member 2's `trigger_repair_alerts(conn, machine_id)` hook. The `Access` returned by `allow` supplies `user` and `scope`; endpoints enforce `own` versus `all` scope with scoped repository queries or explicit ownership checks.

The router is deliberately **not mounted** in `backend/main.py`. The proposed migration in `docs/proposed_member3_migration_001.sql` has not been approved or applied. Several repository statements require those additional columns and constraints, so exposing the routes before migration approval/application would fail at runtime. Member 2's notification package also needs to be placed in the shared `backend/` package layout before supplying its hook. Member 1 currently launches top-level `config`, `database`, and `routers` modules from the `backend` directory, while Member 3 imports the repo-root `backend` and `member3` packages; the shared launch/package path must be normalized before the router can be imported by the app.

The intended factory wiring is conceptually:

```python
create_member3_router(
    connection_dependency=get_db,
    allow_dependency=allow,
    shared_log_action=log_action,
    repair_notification_hook=trigger_repair_alerts,
)
```

### Exact package and mounting steps for Member 1

1. Treat the repository root as the Python import root. Keep `backend/__init__.py` and launch the app as `backend.main:app` from the repository root with the project's virtual environment. Do not run `python main.py` with the working directory set to `backend/`.
2. Normalize Member 1's imports to package-qualified paths (`backend.config`, `backend.database`, `backend.routers.auth`, and similarly for `core`, `queries`, and services). Member 3 already imports `backend.*`; its standalone business rules import `member3.*` from the same repository root. Do not duplicate either package under `backend/`.
3. In `backend/main.py`, after importing the shared providers, import Member 2's hook from its agreed package location and add:

   ```python
   from backend.core.audit import log_action
   from backend.core.rbac import allow
   from backend.database import get_db
   from backend.routers.member3 import create_member3_router
   from backend.services.member2.notifications import trigger_repair_alerts  # final path to be agreed

   app.include_router(create_member3_router(
       connection_dependency=get_db,
       allow_dependency=allow,
       shared_log_action=log_action,
       repair_notification_hook=trigger_repair_alerts,
   ))
   ```

   Adjust only the Member 2 import to the package path agreed with that member. Retain the shared pool, JWT dependency, `allow`, `Access`, permission table, and audit helper; Member 3 supplies none of those systems.
4. Mount only after Member 1 approves and applies the migration below, verifies the unique-index preflight queries, provisions the required permissions (`jobs`, `diesel`, `machines`, `repairs`, `tools`, `bills`, `payments`) with appropriate `own`/`all` scopes, and the team approves notification delivery policy. The router has no public/unauthenticated endpoint: each route depends on `allow(module, action)`.

Migration prerequisites in `docs/proposed_member3_migration_001.sql`: add job event/meter/pause/stuck/billable fields; snapshot the booking group discount; add repair booking/completion fields; add tool rate/charge/deposit snapshots; add positive/nonnegative amount checks and unique booking-bill, rental-bill, job-log, and active-tool indexes. Member 1 must review legacy data/backfill and run the documented duplicate checks before applying it. The migration remains proposal-only; this work has not changed `backend/schema.sql` or applied DDL.

The Member 3 services pass writes to Member 1's audit helper through the adapter. Business/service tests retain a local audit-repository fallback; the API factory supplies the shared helper.

## Frontend-compatible routes prepared

The primary paths use the v4 frontend's `/api` prefix and names. Responses serialize aware timestamps in UTC with a `Z` suffix and Decimal values as strings:

| Method and path | Permission | Request/behavior |
|---|---|---|
| `GET /api/jobs` | `jobs.read` | Today's jobs for the authenticated operator. |
| `GET /api/jobs/{job_id}` | `jobs.read` | Own job under `own` scope; all jobs only under `all` scope. |
| `POST /api/jobs/{job_id}/start` | `jobs.update` | `{meter_reading, started_at?}`. |
| `POST /api/jobs/{job_id}/pause` | `jobs.update` | `{meter_reading, reason, paused_at?}`. |
| `POST /api/jobs/{job_id}/resume` | `jobs.update` | No request body, matching the frontend. |
| `POST /api/jobs/{job_id}/end` | `jobs.update` | `{meter_reading, actual_acres, photo_reference?, confirmation_code, ended_at?}`. |
| `GET /api/diesel` | `diesel.read` | Own entries for operator `own` scope, all entries for `all` scope. |
| `POST /api/diesel` | `diesel.create` | `{machine_id, booking_id?, litres, cost, recorded_at?}`. Booking may reference the main machine or its tractor. |
| `GET /api/machines` | `machines.read` | Requires `all` scope; returns service warnings. |
| `GET /api/repairs` | `repairs.read` | Own reported repairs for operator `own` scope, all for `all` scope. |
| `POST /api/repairs` | `repairs.create` | `{machine_id, type:"breakdown"|"service", issue, cost?, booking_id?, reported_at?}`. A breakdown invokes the injected Member 2 hook within the transaction. |
| `POST /api/repairs/{repair_id}/done` | `repairs.update` | `{machine_id?, completion_details?, cost?, completed_at?}`; machine ID can be omitted as in the frontend. |
| `PATCH /api/machines/{machine_id}` | `repairs.update` | Compatibility action `{mark_serviced:true, service_id, completion_details?, cost?, completed_at?}`. Requires `all` scope and completes that specific open service record through the existing audited service workflow. It cannot reset the interval without a real service record. |
| `GET /api/tools` | `tools.read` | Requires `all` scope; tool counter response `{tools, rentals}`. |
| `POST /api/tools/checkout` | `tools.create` | `{machine_id, farmer_id, days_booked, condition_out}`. A farmer may only select their own ID; `all` scope is staff-side. |
| `POST /api/tools/rentals/{rental_id}/checkin` | `tools.update` | `{condition_in, damage_fee, assessed_late_days?, cleared_for_rental?}`. Own scope is restricted to the rental's farmer. |
| `GET /api/bills` | `bills.read` | v4 shape `{summary:{total_due,total_paid,count},items:[...]}` with own/all scope. |
| `GET /api/bills/{bill_id}` | `bills.read` | One bill under the same own/all scope. |
| `POST /api/bills/remind` | `bills.update` | `{bill_id}`. Requires `all` scope; locks and checks an unpaid bill, then creates an in-app notification for its farmer and a shared audit entry. It does not send SMS. |
| `GET /api/payments` | `payments.read` | Own farmer payment records or all records under `all` scope. |
| `POST /api/payments` | `payments.create` | `{bill_id, amount, mode:"cash"|"upi"}`; requires `all` scope (staff/owner). |

The `mark_serviced` compatibility route requires a service record ID. The canonical workflow remains `POST /api/repairs` with `type:"service"`, followed by `POST /api/repairs/{id}/done`; both routes use the same state checks and audit path. The bill reminder uses Member 1's existing `notifications` table and is an in-app-only action.

## Authorization and audit

The router factory receives Member 1's `allow` function, which resolves JWT identity and database permissions and returns an `Access`. The router reads `access.user["id"]`, `access.user["role"]`, and `access.scope`; it never accepts an actor ID from the request. Job transitions verify booking operator ownership in the service. Own-scope diesel, repair, bill, payment, and tool actions are constrained to their appropriate operator/farmer records. Global machine/tool lists and staff payment recording require `all` scope.

Every write route passes Member 1's `log_action` callback to its service. Audit writes occur in the same transaction as the operation. Routes still are not mounted until the migration is available.

## Breakdown notification handoff and pending policy

`backend/services/member3/notifications.py` is a thin adapter; it creates no notification tables or records. It calls the supplied `trigger_repair_alerts(conn, machine_id)` implementation. Member 2's current query selects booked reservations where the machine is either `bookings.machine_id` or `bookings.tractor_id`. Member 3's affected-booking list includes booked and in-progress bookings.

The team must decide:

- Whether an in-progress booking should receive a repair notification (Member 2 currently selects only `booked`).
- Whether repeated breakdown reports for the same machine/booking should send duplicate alerts (Member 2's current hook has no deduplication).
- How to limit alerts to bookings affected by this specific breakdown instead of all booked rows attached to that machine.
- How production SMS delivery happens after commit. The current Member 2 code calls a print-based SMS stub during the transaction; a real external send cannot be rolled back. Use an outbox/post-commit dispatcher before enabling SMS.
- Whether repeated bill reminders should create another in-app notification, be deduplicated, or be rate-limited. The current endpoint records every authorized reminder request; no new policy or deduplication constraint was invented.

The repair hook remains injected and is not imported from or coupled to Member 2's branch in this change. Because the hook currently runs inside the breakdown transaction, it must remain database-only until external SMS is moved to an outbox/post-commit worker.

The breakdown endpoint invokes the hook before the database transaction commits so notification rows can roll back together. Until the SMS side effect is moved behind commit and the above policy is confirmed, the hook should remain a stub or be configured to create only in-app notification rows.

## SQL, transactions, and schema dependencies

SQL lives in `backend/repositories/member3/` and uses Psycopg `%s` placeholders. There is no user-value interpolation. Job completion, payments, breakdown/notification creation, repair completion, and tool return use one transaction; relevant rows are locked with `FOR UPDATE`. Unique indexes in the proposed migration protect one job log/bill per booking and one active tool rental per machine.

Member 1 must review and apply the proposal before routes mount. It adds precise stuck seconds/billable hours, repair booking/completion fields, tool price/settlement snapshots, booking-time group discount snapshot, and duplicate/amount constraints. No shared schema file was modified by Member 3.

Tool settlement follows the current provisional deposit-offset policy. Rs. 300 daily rent, Rs. 300 per assessed late day, Rs. 1,000 deposit, partial-day rounding, and general deposit allocation/refund wording still need team confirmation; group discount does not reduce late or damage charges.

## Beginner explanation

Member 1's `allow` checks the signed-in JWT user and asks the permissions table what that user may do. It returns `Access`, including whether the user can see all records or only their own. A router passes that identity and Member 1's audit helper into Member 3's services. Services run the existing Python rules and coordinate a transaction. Repositories contain the SQL and bind values separately, so submitted text remains data. The router stays unmounted until the approved database columns exist and the notification handoff is safe.
