# Operations API Contract: Jobs, Billing, Repairs & Tools

All routes start with `/api`. Times are Indian time (`+05:30`) and amounts are numbers.
"Own" means the operator's own jobs and reports, or the farmer's own bills.

| Method and path | Permission | What it does |
|---|---|---|
| `GET /jobs` | jobs: read | Today's jobs, plus any job that is still running |
| `GET /jobs/{booking_id}` | jobs: read | One job |
| `POST /jobs/{booking_id}/start` | jobs: update | `{meter_reading}` |
| `POST /jobs/{booking_id}/pause` | jobs: update | `{reason: "stuck" or "breakdown", meter_reading?, machine_id?, issue?}` |
| `POST /jobs/{booking_id}/resume` | jobs: update | `{meter_reading?}`, the body may be left out |
| `POST /jobs/{booking_id}/end` | jobs: update | `{meter_reading, actual_acres, confirmation_code, photo_reference?}`, makes the bill |
| `GET /diesel`, `POST /diesel` | diesel: read, create | `{machine_id, litres, cost, booking_id?, recorded_at?}` |
| `GET /repairs` | repairs: read | Open repairs first |
| `POST /repairs` | repairs: create | `{machine_id, type: "breakdown" or "service", issue, cost?, booking_id?}` |
| `POST /repairs/{repair_id}/done` | repairs: update | `{cost?, completion_details?}` |
| `GET /tools` | tools: read, all rows | `{tools, rentals}`, with `late_days` for every tool that is out |
| `POST /tools/checkout` | tools: create | `{machine_id, farmer_id, days_booked, condition_out}` |
| `POST /tools/rentals/{rental_id}/checkin` | tools: update, all rows | `{condition_in, damage_fee?, assessed_late_days?, late_days_reason?, cleared_for_rental?}` |
| `GET /bills`, `GET /bills/{bill_id}` | bills: read | The list comes with `{summary: {total_due, total_paid, count}, items}` |
| `POST /bills/remind` | bills: update, all rows | `{bill_id}`, sends an app message and an SMS |
| `GET /payments`, `POST /payments` | payments: read, create | `{bill_id, amount, mode: "cash" or "upi"}` |

The machine list and "mark serviced" are in `routers/master_data.py`.

## Rules

- Only the operator who has the job can start, pause, resume or end it. Times come from the server,
  because the operator's pay is worked out from them.
- Ending a job needs the farmer's 4-digit code. It makes the bill, frees the machines, adds the hours
  to the machine **and** the tractor that pulled it, and sends the farmer the amount by SMS.
- An hourly bill is (end meter - start meter - stuck time) x rate. An acre bill is acres x rate. The
  farmer's group discount is the one saved with the booking. GST is 0.
- Stuck time counts in steps of 0.01 hour, so quantity x rate - discount is always exactly the amount.
- A machine is in repair while a breakdown or service is open, or when its service is due.
- A breakdown asks every farmer with a later booking on that machine: KEEP, NEW or CANCEL.
- An operator can report a breakdown only for a machine they have a job with. The job is found for them.
- **Ask for the meter reading at pause and at resume.** With both, stuck time is what the meter moved in
  between, so a pause with the engine off takes nothing off the bill. If one is missing, clock time is used.
  Ending a paused job uses the end meter as the second reading.
- If a pause is longer than the time on the meter, the job is billed for 0 hours instead of being refused.
- A job billed by the acre needs more than 0 acres. A bill of Rs 0 is saved as paid.
- Pausing with the reason "breakdown" reports the repair at once. `machine_id` is needed only when the job
  uses two machines. A breakdown reported any other way also pauses the job that is running on that machine.
- A job cannot be resumed while one of its machines is in repair. When the repair is done, the operator gets
  a message. Or the operator ends the job with the acres finished so far (0 is allowed here), and the rest
  of the field becomes a callback for the office.
- `blocked_by` on a job is the code of the machine in repair. An operator can run one job at a time.
- `needs_move` on a booking means its machine is in repair or its operator is off duty.
  `PATCH /bookings/{id}/move` gives it a free machine and operator at the same time of day.
- When an operator goes on leave or is deactivated, their upcoming jobs move to free operators. The office
  gets a message about jobs that could not be moved. This is refused while the operator is in a job.
- When a job brings a machine to its service hours, the office gets a message (type `service`).
- A breakdown also tells all active staff and the owner, and the farmer whose job is running, in the app
  only (type `breakdown`, no answer needed). The farmer also gets an app message with each bill (type `bill`).
- For operators, the server sets the time of a diesel entry or breakdown, and the repair cost starts at 0.
  Others may send an earlier time, never a future one.
- A machine cannot be set to available or busy while it has an open repair or its service is due.
- Small tools take no diesel.
- A tool's deposit pays for rent, late days and damage. In the plan's example that is
  Rs 600 + 900 + 500 = 2,000, so the Rs 1,000 deposit is kept and Rs 1,000 goes on a bill
  as 1 lot, with the rent, late fee, damage and deposit in the description.

## Additional Policy Notes

- Every day that has started after the due time counts as a full late day. Staff can send another
  number, or 0 to waive the fee, but only with `late_days_reason`. The counted days and the reason are kept
  in the history.
- A damaged tool stays "in repair" until staff mark it as available.
