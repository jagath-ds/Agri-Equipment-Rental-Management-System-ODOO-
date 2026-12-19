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
| `POST /api/v1/machines/{machine_id}/diesel-entries` | Record a fuel fill, optionally tied to a booking/job | `{litres:string, cost:string, recorded_at:timestamp, booking_id?:id}` | `{diesel_entry_id, machine_id, booking_id, litres, cost, recorded_at}` |
| `POST /api/v1/machines/{machine_id}/breakdowns` | Report a breakdown and mark machine unavailable | `{description, reported_at:timestamp, booking_id?:id}` | `{repair_id, machine_id, booking_id, state:"open", availability_status:"in_repair"}` |
| `POST /api/v1/machines/{machine_id}/repairs/{repair_id}/complete` | Complete one repair | `{completed_at:timestamp, details, cost:string}` | `{repair_id, state:"completed", cost, availability_status}` |
| `POST /api/v1/machines/{machine_id}/services/start` | Start scheduled/preventive service | `{service_id, started_at:timestamp}` | `{service_id, state:"in_progress", availability_status:"in_service"}` |
| `POST /api/v1/machines/{machine_id}/services/{service_id}/complete` | Complete service and advance due threshold | `{completed_at:timestamp, details, cost:string}` | `{service_id, state:"completed", engine_hours, next_service_due_at_hours, availability_status}` |
| `GET /api/v1/machines/{machine_id}/service-status` | Read engine hours and service warning | None | `{machine_id, engine_hours, service_interval_hours, service_due_at_hours, service_status, availability_status}` |

## Tools, bills, and payments

| Method and path | Purpose | Request | Successful response |
|---|---|---|---|
| `POST /api/v1/tools/{tool_id}/checkouts` | Check out one available small tool to the authenticated farmer | `{expected_return_at:timestamp, booked_days:string, condition_out}` | `{rental_id, tool_id, farmer_id, state:"checked_out", checked_out_at, expected_return_at, rental_per_day:"300", deposit:"1000"}` |
| `POST /api/v1/tool-rentals/{rental_id}/check-in` | Record return condition and settle charges | `{checked_in_at:timestamp, condition_in, assessed_late_days:string, damage_charge:string, cleared_for_rental:boolean}` | `{rental_id, tool_id, farmer_id, state:"returned", charges:{rental, late_fee, damage, total}, deposit_settlement:{applied, refund_due, balance_due}, availability_status}` |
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
- Tool pricing is supplied through `ToolRentalPricing` rather than embedded in calculation code. Its v4 defaults are Rs. 300 per booked day, Rs. 300 per assessed late day, and a Rs. 1,000 deposit. Late-day counts passed to settlement are already assessed; the API/integration must follow the team's eventual partial-day rule.
- Diesel records require machine ID, positive litres, non-negative cost, and a timezone-aware recorded time. `booking_id` is optional. Cost summation helpers filter an existing collection for a machine or booking; they do not replace shared reporting endpoints.
- A reported breakdown creates an open repair record, which makes the machine unavailable. Completing one repair leaves it unavailable if other repairs, active jobs, service work, or due/overdue servicing still block booking. Maintenance helpers expose availability status for the shared booking service to check.
- Service status is `warning` inside the 10-hour window before the threshold, `due` at the threshold, and `overdue` above it. Due and overdue block bookings. Successful service completion sets the next threshold to actual engine hours at completion plus the configured interval; ordinary repair completion leaves the threshold unchanged.
- Job execution transitions are `assigned → in_progress ↔ paused → completed`. Each pause interval is accumulated. Engine hours are the physical meter difference (including any stuck time reflected by the meter); billable hours subtract accumulated stuck duration. On successful completion, hourly or acreage billing calls the existing tested billing helpers once in that in-memory execution result.
- Confirmation codes are four-character digit strings, never integers, so leading zeros such as `0427` are preserved. Each transition checks operator ownership. The eventual API must also enforce the shared backend's operator RBAC permission and ownership scope.
- Deposit settlement currently assumes the deposit offsets charges, with unused funds refundable and any excess charges due. **Unresolved ambiguity:** the brief does not say whether deposits must be applied to charges, refunded in full, or forfeited for damage/late return, nor what damage deductions or refund approval workflow applies. Confirm this policy before production use.

## Provisional location and integration dependencies

`member3/business_logic/` contains persistence-free billing, job execution, diesel, maintenance, and tool-rental rules. The corresponding `tests/test_member3_*.py` files exercise them. A remote `origin/backendm1` branch contains a FastAPI entry point and SQLAlchemy models (`Booking`, `JobLog`, `Machine`, `Repair`, `ToolRental`, `Bill`, `Payment`, and RBAC `Permission`/`Role`), but it is deliberately not merged into this Member 3 branch. Do not add routes, database sessions, notifications, or duplicate models here. Integration requires Member 1's readiness and agreement on model mappings, permissions, and transactional reporting. The existing models have machine engine hours, service thresholds, booking-associated diesel fields, repair state and tool-rental charge/deposit fields; however, they have no separate billable-hours field, no unique bill constraint on `booking_id`, no completed repair/service timestamps/details, and no integrated API auth/RBAC dependency. Partial-day late-fee rounding and deposit allocation policy remain pending team confirmation. Affected-booking notification integration should call Member 2's agreed notification interface; this module intentionally does not implement notifications.
