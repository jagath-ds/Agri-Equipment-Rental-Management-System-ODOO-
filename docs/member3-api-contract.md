# Member 3 proposed API contract (provisional)

The current Member 3 branch has no shared backend; a remote `origin/backendm1` branch contains a proposed FastAPI app and models and is not merged. These routes are proposals for integration into the team's FastAPI application; they do not create a competing application, database model, authentication system, or connection. All paths assume an authenticated organization context supplied by the shared backend. IDs are opaque strings. Timestamps use ISO 8601 with timezone. Money and measured quantities are serialized as decimal strings to avoid floating-point rounding.

## Operations and maintenance

| Method and path | Purpose | Request | Successful response |
|---|---|---|---|
| `GET /api/v1/operators/{operator_id}/day-plan?date=YYYY-MM-DD` | Read operator's assigned jobs | Date query | `{operator_id, date, jobs:[{job_id, booking_id, machine_id, customer_id, planned_start, location, status}]}` |
| `POST /api/v1/jobs/{job_id}/start` | Start an assigned job | `{meter_reading:"123.4", started_at?:timestamp}` | `{job_id, status:"in_progress", started_at, starting_meter}` |
| `POST /api/v1/jobs/{job_id}/pause` | Pause running job for a stuck condition or breakdown | `{meter_reading, reason:"stuck"|"breakdown", paused_at?:timestamp}` | `{job_id, status:"paused", paused_at, meter_reading}` |
| `POST /api/v1/jobs/{job_id}/resume` | Resume paused job and accumulate pause duration | `{meter_reading, resumed_at?:timestamp}` | `{job_id, status:"in_progress", resumed_at, meter_reading, accumulated_stuck_minutes}` |
| `POST /api/v1/jobs/{job_id}/end` | End and confirm a job; calculate engine hours, billable hours and final bill once | `{meter_reading, actual_acres:string, photo_reference:string, confirmation_code:string, ended_at?:timestamp}` | `{job_id, status:"completed", ending_meter, actual_acres, engine_hours, stuck_hours, billable_hours, photo_reference, bill}` |
| `POST /api/v1/jobs/{job_id}/diesel-entries` | Record fuel used/added | `{quantity_liters, entry_type:"consumed"|"refill", recorded_at, notes?:string}` | `{diesel_entry_id, job_id, quantity_liters, entry_type, recorded_at}` |
| `POST /api/v1/jobs/{job_id}/breakdowns` | Report machine breakdown | `{occurred_at, meter_reading, description, severity?:string}` | `{breakdown_id, job_id, status:"open", occurred_at}` |
| `POST /api/v1/breakdowns/{breakdown_id}/repair-completion` | Record repair completion | `{completed_at, repair_notes, cost?:string, machine_available:boolean}` | `{breakdown_id, status:"repaired", completed_at, machine_available}` |

## Tools, bills, and payments

| Method and path | Purpose | Request | Successful response |
|---|---|---|---|
| `POST /api/v1/tool-rentals/{rental_id}/checkout` | Check out booked tools | `{checked_out_at, items:[{tool_id, quantity, condition}]}` | `{rental_id, status:"checked_out", checked_out_at, items}` |
| `POST /api/v1/tool-rentals/{rental_id}/check-in` | Return tools and assess charges | `{checked_in_at, items:[{tool_id, quantity, condition}], late_days:string, damage_charge?:string}` | `{rental_id, status:"checked_in", charges:{rental, late_fee, damage, total}, deposit_settlement}` |
| `POST /api/v1/jobs/{job_id}/bills` | Create final job bill | `{billing_mode:"hourly"|"acreage", booked_rate, starting_meter?, ending_meter?, stuck_hours?, actual_acres?, group_discount_percent?:string}` | `{bill_id, base_amount, discount_amount, gst_amount:"0", total_amount, amount_paid:"0", balance_due, status:"unpaid"}` |
| `GET /api/v1/bills/{bill_id}` | Read bill and payment state | None | `{bill_id, lines, base_amount, discount_amount, gst_amount, total_amount, amount_paid, balance_due, status}` |
| `POST /api/v1/bills/{bill_id}/payments` | Record a payment | `{amount, method, received_at, reference?:string}` | `{payment_id, bill_id, amount_paid, balance_due, status:"unpaid"|"partly_paid"|"paid"}` |

Validation errors should return `422` with field details for bad meter order, negative quantities or charges, discounts outside 0–100%, invalid payment amounts, and overpayments. Missing resources should return `404`; invalid job or rental state transitions should return `409`. Shared backend should define its standard error envelope and authorization rules.

## Business rules implemented in the provisional module

- Hour billing: `(ending meter - starting meter - stuck hours) × booked hourly rate`.
- Acre billing: `actual acres × booked per-acre rate`.
- A caller-supplied group discount percentage is applied to the base; values outside 0–100 are rejected. GST is fixed at zero per the supplied brief.
- Payments cannot be negative or exceed the bill total. Status is `unpaid` at zero paid, `partly_paid` between zero and total, and `paid` at the total.
- Tool charges are quantity × booked rate plus late and damage charges. A supplied discount only applies to the tool rental portion; it does not reduce late or damage charges. Whether agricultural group discounts should apply to tool rental itself is unresolved and needs team confirmation. The v4 example is Rs. 600 rent + Rs. 900 assessed late fees + Rs. 500 damage − Rs. 1,000 deposit = Rs. 1,000 due.
- Tool late fees are Rs. 300 per late day under the v4 plan (`late fee = late days × Rs. 300`). Whether any partial late day rounds up, down, or proportionally is pending team confirmation. The rent amount comes from the booked rental rate.
- Job execution transitions are `assigned → in_progress ↔ paused → completed`. Each pause interval is accumulated. Engine hours are the physical meter difference (including any stuck time reflected by the meter); billable hours subtract accumulated stuck duration. On successful completion, hourly or acreage billing calls the existing tested billing helpers once in that in-memory execution result.
- Confirmation codes are four-character digit strings, never integers, so leading zeros such as `0427` are preserved. Each transition checks operator ownership. The eventual API must also enforce the shared backend's operator RBAC permission and ownership scope.
- Deposit settlement currently assumes the deposit offsets charges, with unused funds refundable and any excess charges due. **Unresolved ambiguity:** the brief does not say whether deposits must be applied to charges, refunded in full, or forfeited for damage/late return, nor what damage deductions or refund approval workflow applies. Confirm this policy before production use.

## Provisional location and integration dependencies

`member3/business_logic/billing.py` and `job_execution.py` contain persistence-free Python rules. `tests/test_member3_billing.py` and `test_member3_job_execution.py` exercise them. A remote `origin/backendm1` branch now contains a FastAPI entry point and SQLAlchemy models (`Booking`, `JobLog`, `Machine`, `Bill`, and RBAC `Permission`/`Role`), but it has not been merged into `main` or this Member 3 branch. Do not wire routes or alter those models until Member 1 confirms the shared interfaces. The current `Bill` model does not declare a unique constraint on `booking_id`; database integration needs a transaction/locking or uniqueness rule to prevent duplicate bills under concurrent completion requests. Integration also needs agreed timestamp storage, job log/meter mappings, confirmation-code handling, operator role/scope enforcement, and the assigned field acreage to validate actual work. Partial-day late-fee rounding remains pending confirmation.
