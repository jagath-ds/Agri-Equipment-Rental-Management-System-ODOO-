# Member 3 API and integration contract

## Implementation state

This branch contains the `backendm1` merge and a Member 3 integration layer using Member 1's Psycopg 3 pool and schema. Member 3 routes are built by `backend.routers.member3.create_member3_router`, but are **not mounted** by `backend.main`. The router factory requires Member 1 to provide the shared connection dependency, database-backed permission dependency, authenticated user ID getter, billing scope provider, and a farmer-record authorization callback for tool checkout. There are no default or temporary authentication rules.

The route and service implementations are integration scaffolding against the current schema. The proposed migration in `docs/proposed_member3_migration_001.sql` has not been run. Until Member 1 approves and applies an agreed migration, SQL that refers to proposed columns will fail against a fresh copy of the present `backend/schema.sql`.

## Routes prepared by the router factory

All routes are under `/api/v1`. Every route requires the named shared permission; Member 1 must map these module/action names to the database-driven RBAC tables and enforce role and scope. Operator job services also compare the booking's assigned `operator_id` to the authenticated user ID. A job response does not select or return the farmer's four-digit confirmation code.

| Method and path | Permission | Function |
|---|---|---|
| `GET /operators/me/day-plan?date=YYYY-MM-DD` | `jobs.read` | List the authenticated operator's assigned jobs for that local day. |
| `GET /jobs/{job_id}` | `jobs.read` | Read one job only when assigned to the authenticated operator. |
| `POST /jobs/{job_id}/start` | `jobs.update` | Start using `{meter_reading, started_at?}`. |
| `POST /jobs/{job_id}/pause` | `jobs.update` | Pause using `{meter_reading, reason: "stuck"|"breakdown", paused_at?}`. |
| `POST /jobs/{job_id}/resume` | `jobs.update` | Resume the paused job and add elapsed pause time. |
| `POST /jobs/{job_id}/end` | `jobs.update` | Complete using `{meter_reading, actual_acres, photo_reference, confirmation_code, ended_at?}`. Bill generation and job completion share one transaction. |
| `GET /machines` | `machines.read` | List machines with service warning information. |
| `GET /machines/{machine_id}/diesel-entries` | `diesel.read` | List diesel entries for one machine. |
| `POST /machines/{machine_id}/diesel-entries` | `diesel.create` | Create `{machine_id, booking_id?, litres, cost, recorded_at}`. `booking_id` may be omitted. |
| `GET /repairs` | `repairs.read` | List repair and service records. |
| `POST /machines/{machine_id}/breakdowns` | `repairs.create` | Create `{machine_id, booking_id?, issue, reported_at}`, mark unavailable, and return affected booking IDs for Member 2's notification integration. |
| `POST /machines/{machine_id}/repairs/{repair_id}/complete` | `repairs.update` | Record `{machine_id, completion_details, cost, completed_at?}`. Other blockers still keep the machine unavailable. |
| `POST /machines/{machine_id}/services/start` | `repairs.create` | Start a maintenance service. |
| `POST /machines/{machine_id}/services/{service_id}/complete` | `repairs.update` | Record `{details, cost, completed_at?}` and advance service threshold. |
| `GET /tools` | `tools.read` | List small tools and active tool rentals. |
| `POST /tools/{tool_id}/checkouts` | `tools.create` | Check out with `{machine_id, farmer_id, days_booked, condition_out}`. |
| `POST /tool-rentals/{rental_id}/check-in` | `tools.update` | Return using `{condition_in, damage_fee, assessed_late_days?, cleared_for_rental}` and settle deposit. |
| `GET /bills` | `bills.read` | Return farmer-owned bills for `own` scope or all authorized bills for `all` scope. |
| `GET /bills/{bill_id}` | `bills.read` | Read one bill with the same own/all billing scope check. |
| `POST /payments` | `payments.create` | Record `{bill_id, amount, mode: "cash"|"upi"}`. |
| `GET /payments` | `payments.read` | List payment records for authorized billing staff/owners. |

The caller must ensure the permissions above represent actual Member 1 RBAC semantics. In particular, staff-only payment recording, role-scoped tool checkout, owner-only financial visibility, and farmer-own-bills access must be mapped explicitly before the router is mounted. Admin corrections and audit policy remain unimplemented pending the team's agreed rules.

## Business rules carried into services

- Job completion validates state, operator ownership, meter order, area, and four-digit code (string, retaining leading zeros). It stores meter/engine time separately from billable time. Stuck duration is not charged, but physical machine meter hours still advance servicing.
- A completed hourly or acreage job creates one bill using the saved booking rate and booking-time group discount snapshot. GST is zero. Job log, bill, booking status, machine hours, and audit write run in one database transaction.
- Payment insertion locks the bill row before calculating its balance. That serializes simultaneous payments for one bill; a negative amount or overpayment is rejected and the bill status becomes unpaid, partly paid, or paid.
- Diesel litres must be positive; cost must be non-negative; timestamps must satisfy the pure business validation. A linked booking must use the same machine.
- Repairs and servicing share the existing `repairs` table. Repair completion does not advance the service threshold. A successful service sets the next threshold to current physical engine hours plus configured interval. Due service blocks new bookings; the warning window begins ten hours before due.
- Tool rent and late fees use saved rates, not current rates at return. The v4 defaults are Rs. 300 per booked day, Rs. 300 per assessed late day, and Rs. 1,000 deposit. The provisional deposit rule offsets rent, late fees and damage; surplus is refundable and a deficit is billed. The v4 example settles to Rs. 1,000 outstanding. Partial-day rounding and this general deposit allocation need team confirmation. A group discount is not applied to late fees or damage.

## Direct SQL and safety

Each SQL statement lives in `backend/repositories/member3/`. Values are passed separately to `conn.execute(STATEMENT, params)` with Psycopg `%s` placeholders. SQL text is never built from a user value. The current queries do not accept dynamic table or column names. Job completion locks booking and machine rows; payments lock the bill row; tool checkout locks the machine and checks for an active rental while holding that lock; repair and return flows lock their records. Database unique indexes are still needed to protect against duplicate bills/rentals if another writer does not follow the same locking protocol.

For example, `WHERE id = %s` plus `(booking_id,)` tells PostgreSQL to treat the ID as a value. Text that looks like SQL therefore stays data and cannot add another command. `FOR UPDATE` asks PostgreSQL to make another transaction wait before changing the same row. `with conn.transaction()` commits all statements together, or rolls all of them back if any statement fails.

## Required coordination before mounting

1. Member 1 supplies and approves the auth/RBAC dependency contract, including role and record-scope enforcement, and migration review.
2. Member 1 approves and applies the proposal after checking duplicate records and compatibility with current API/status conventions. Member 1's booking creation flow must capture `users.group_discount_pct` into the proposed `bookings.group_discount_pct` snapshot. Do not apply it from this branch.
3. Confirm audit event field/action conventions and whether audit failures should abort each transaction.
4. Member 2 supplies the notification interface for affected bookings; breakdown service currently returns those booking records and creates no competing notification system.
5. Confirm partial-day late fee rounding and the general deposit allocation/refund policy.
6. Configure an isolated PostgreSQL test database before claiming database integration tests. No production or shared database URL may be used for destructive test setup.

## Beginner explanation

The pure Python business logic remains the calculator and rule checker. A service coordinates one business action: it loads and locks the needed records, asks the pure logic to validate/calculate, asks a repository to run SQL, and records an audit event. Repositories contain only SQL and parameter binding. Pydantic schemas check the shape of incoming API data. The router connects HTTP requests to services, but it waits for the real authentication and permission dependencies before it can be mounted. This lets the evaluator see the SQL clearly without duplicating the team's database connection or authentication code.
